import pytest
from aiogram import types
from aiogram.exceptions import TelegramNetworkError
from aiogram.types import ErrorEvent
from datetime import datetime, timezone

import application.telegram_bot.bot_controller as bc


class _DummyError(Exception):
    pass


class _FakeBot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text):
        self.sent.append((chat_id, text))


def _make_event():
    message = types.Message(
        message_id=1,
        date=datetime.now(timezone.utc),
        chat=types.Chat(id=1, type="private"),
        text="boom",
    )
    return ErrorEvent(update=types.Update(update_id=1, message=message), exception=_DummyError("boom"))


class TestSendErrorToErrorChat:
    @pytest.mark.asyncio
    async def test_sends_message_to_configured_chat(self, monkeypatch):
        fake_bot = _FakeBot()
        monkeypatch.setattr(bc, "__bot", fake_bot)
        monkeypatch.setattr(bc, "get_error_chat_id", lambda: 777)

        await bc._send_error_to_error_chat(_make_event())

        assert len(fake_bot.sent) == 1
        chat_id, text = fake_bot.sent[0]
        assert chat_id == 777
        assert "_DummyError" in text
        assert "boom" in text

    @pytest.mark.asyncio
    async def test_does_not_send_when_chat_not_configured(self, monkeypatch):
        fake_bot = _FakeBot()
        monkeypatch.setattr(bc, "__bot", fake_bot)
        monkeypatch.setattr(bc, "get_error_chat_id", lambda: 0)

        await bc._send_error_to_error_chat(_make_event())

        assert fake_bot.sent == []

    @pytest.mark.asyncio
    async def test_send_failure_is_swallowed(self, monkeypatch):
        async def failing_send(chat_id, text):
            raise RuntimeError("network error")

        fake_bot = _FakeBot()
        fake_bot.send_message = failing_send
        monkeypatch.setattr(bc, "__bot", fake_bot)
        monkeypatch.setattr(bc, "get_error_chat_id", lambda: 777)

        # Не должно упасть, несмотря на ошибку отправки.
        await bc._send_error_to_error_chat(_make_event())


class _FakeDispatcher:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)

    def run_polling(self, bot):
        if not self.outcomes:
            return
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome


class TestRunBot:
    def test_retries_on_network_error_then_runs(self, monkeypatch):
        sleeps = []
        monkeypatch.setattr(bc, "__bot", object())
        monkeypatch.setattr(bc, "dp", _FakeDispatcher(
            [TelegramNetworkError(object(), "Temporary failure in name resolution"), None]
        ))
        monkeypatch.setattr(bc.time, "sleep", lambda s: sleeps.append(s))
        monkeypatch.setenv("BOT_RETRY_DELAY_SEC", "2")

        bc.run_bot()

        # Одна сетевая ошибка -> одна пауза, затем успешный запуск и выход.
        assert sleeps == [2]

    def test_exits_cleanly_on_first_success(self, monkeypatch):
        sleeps = []
        monkeypatch.setattr(bc, "__bot", object())
        monkeypatch.setattr(bc, "dp", _FakeDispatcher([None]))
        monkeypatch.setattr(bc.time, "sleep", lambda s: sleeps.append(s))
        monkeypatch.setenv("BOT_RETRY_DELAY_SEC", "3")

        bc.run_bot()

        assert sleeps == []