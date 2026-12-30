import asyncio
import threading

import pytest

import application.telegram_bot.bot_processor as bp
from application.telegram_bot.bot_dto import BotAnswer


class _FakeMessage:
    def __init__(self, text=None, from_user=None, chat=None):
        self.text = text
        self.from_user = from_user
        self.chat = chat


class _FakeUser:
    def __init__(self, first_name="Тест", username=None, id=1):
        self.first_name = first_name
        self.username = username
        self.id = id


class _FakeChat:
    def __init__(self, id=1, type="private"):
        self.id = id
        self.type = type


def _set_module_global(name, value):
    setattr(bp, name, value)


@pytest.fixture(autouse=True)
def _reset_globals():
    bp.foul_lang_triggers.clear()
    bp.greet_triggers.clear()
    bp.joke_triggers.clear()
    # Глобалы модуля с именем __xxx: в классе Python манглирует ссылку
    # bp.__users_repository -> bp._ClassName__users_repository, поэтому задаём
    # их через setattr, чтобы достучаться до настоящего атрибута модуля.
    _set_module_global("__users_repository", None)
    _set_module_global("__joke_repository", None)
    _set_module_global("__settings_repository", None)
    yield


class TestPrivateChatNoText:
    @pytest.mark.asyncio
    async def test_no_text_returns_empty_answer_without_crash(self, _reset_globals):
        msg = _FakeMessage(
            text=None,
            from_user=_FakeUser(),
            chat=_FakeChat(),
        )

        answer = await bp.process_private_chat_message(msg)

        assert isinstance(answer, BotAnswer)
        assert answer.is_reply is False
        assert answer.is_joke is False


class TestPrivateChatWithText:
    @pytest.mark.asyncio
    async def test_foul_trigger_sets_reply(self, _reset_globals):
        bp.foul_lang_triggers.add("пидор")
        _set_module_global("__users_repository", _FakeUsersRepository())
        _set_module_global("__joke_repository", _FakeJokesRepository())

        msg = _FakeMessage(
            text="Ты пидор",
            from_user=_FakeUser(),
            chat=_FakeChat(),
        )

        answer = await bp.process_private_chat_message(msg)

        assert answer.is_reply is True
        assert "Пошел нахуй" in answer.reply_text


class _FakeUsersRepository:
    def fuck_off_inc(self, user_id):
        pass

    def find_user(self, user_id):
        return 1


class _FakeJokesRepository:
    def get_random_joke(self):
        return "Анекдот"


class _FakeSettingsRepository:
    def __init__(self):
        self.error_chat_id = 0

    def get_error_chat_id(self):
        return self.error_chat_id

    def set_error_chat_id(self, chat_id):
        self.error_chat_id = chat_id


class TestSetErrorChatCommand:
    @pytest.mark.asyncio
    async def test_sets_current_chat_and_confirms(self, _reset_globals):
        fake_settings = _FakeSettingsRepository()
        _set_module_global("__settings_repository", fake_settings)

        msg = _FakeMessage(text="/set_error_chat unit-test-token", from_user=_FakeUser(), chat=_FakeChat(id=777))

        answer = await bp.process_set_error_chat_command(msg)

        assert fake_settings.error_chat_id == 777
        assert answer.is_reply is True
        assert "777" in answer.reply_text

    @pytest.mark.asyncio
    async def test_get_error_chat_id_returns_configured_chat(self, _reset_globals):
        fake_settings = _FakeSettingsRepository()
        fake_settings.error_chat_id = 42
        _set_module_global("__settings_repository", fake_settings)

        assert bp.get_error_chat_id() == 42

    @pytest.mark.asyncio
    async def test_get_error_chat_id_zero_when_none_configured(self, _reset_globals):
        _set_module_global("__settings_repository", _FakeSettingsRepository())

        assert bp.get_error_chat_id() == 0


class TestBlockingWorkOffloaded:
    """Блокирующие вызовы (pymongo, флоу) должны выполняться в рабочих потоках,
    не блокируя event loop: пока такой вызов «завис», другие корутины должны работать."""

    @pytest.mark.asyncio
    async def test_stats_command_blocking_repo_does_not_block_event_loop(self, _reset_globals):
        loop = asyncio.get_running_loop()
        entered = asyncio.Event()
        release = threading.Event()

        class _BlockingUsersRepository:
            def find_user(self, user_id):
                loop.call_soon_threadsafe(entered.set)
                assert release.wait(timeout=5)
                return 3

        _set_module_global("__users_repository", _BlockingUsersRepository())
        msg = _FakeMessage(text="/stats", from_user=_FakeUser(first_name="Тест"), chat=_FakeChat())

        handler_task = asyncio.create_task(bp.process_stats_command(msg))

        # Дожидаемся, пока блокирующий repo-вызов ушёл в рабочий поток.
        await asyncio.wait_for(entered.wait(), timeout=5)

        # Пока рабочий поток заблокирован, loop свободен — другая корутина выполняется.
        probe_done = asyncio.Event()

        async def probe():
            probe_done.set()

        await probe()
        assert probe_done.is_set()

        release.set()
        answer = await handler_task
        assert answer.is_reply is True
        assert "3" in answer.reply_text

    @pytest.mark.asyncio
    async def test_public_chat_flow_runs_in_worker_thread(self, _reset_globals):
        loop = asyncio.get_running_loop()
        entered = asyncio.Event()
        release = threading.Event()

        class _BlockingFlow:
            def handle(self, msg):
                loop.call_soon_threadsafe(entered.set)
                assert release.wait(timeout=5)
                answer = BotAnswer()
                answer.set_reply("ответ")
                return answer

        _set_module_global("__flow_service", _BlockingFlow())
        msg = _FakeMessage(text="привет серёж", from_user=_FakeUser(), chat=_FakeChat(type="group"))

        handler_task = asyncio.create_task(bp.process_public_chat_message(msg))

        await asyncio.wait_for(entered.wait(), timeout=5)

        probe_done = asyncio.Event()

        async def probe():
            probe_done.set()

        await probe()
        assert probe_done.is_set()

        release.set()
        answer = await handler_task
        assert answer.is_reply is True