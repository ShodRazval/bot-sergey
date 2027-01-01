import pytest

import application.telegram_bot.konkurs_processor as kp
from application.games.konkurs_service import KonkursService


def _expire(service: KonkursService, raffle_id: int) -> None:
    """Прошедшее время старта — как будто CONTEST_SECONDS уже прошли."""
    from datetime import datetime, timedelta

    service._KonkursService__started_at[raffle_id] = datetime.now() - timedelta(seconds=service.CONTEST_SECONDS + 1)


class _FakeUser:
    def __init__(self, first_name="Тест", username=None, id=1, last_name=None):
        self.first_name = first_name
        self.username = username
        self.id = id
        self.last_name = last_name


class _FakeChat:
    def __init__(self, id=1):
        self.id = id


class _FakeMessage:
    def __init__(self, chat=None, message_id=42, text=None):
        self.chat = chat or _FakeChat()
        self.message_id = message_id
        self.text = text


class _FakeSentMessage:
    def __init__(self, chat, message_id):
        self.chat = chat
        self.message_id = message_id


class _FakeEditableMessage:
    def __init__(self, text, reply_markup=None):
        self.edited_text = text
        self.edited_markup = reply_markup

    async def edit_text(self, text, reply_markup=None):
        self.edited_text = text
        self.edited_markup = reply_markup


class _FakeCallbackQuery:
    def __init__(self, data, from_user=None, message=None):
        self.data = data
        self.from_user = from_user or _FakeUser()
        self.message = message
        self.answers = []

    async def answer(self, text=None, show_alert=False):
        self.answers.append((text, show_alert))


class _FakeBot:
    def __init__(self):
        self.sent = []
        self.edited = []

    async def send_message(self, chat_id, text, reply_markup=None):
        self.sent.append((chat_id, text, reply_markup))
        return _FakeSentMessage(chat=_FakeChat(id=chat_id), message_id=1000)

    async def edit_message_text(self, chat_id, message_id, text):
        self.edited.append((chat_id, message_id, text))


@pytest.fixture(autouse=True)
def _reset_processor():
    kp.init_konkurs_processor(KonkursService())
    setattr(kp, "__auto_close_tasks", {})
    yield
    for task in list(kp.__dict__["__auto_close_tasks"].values()):
        task.cancel()
    setattr(kp, "__auto_close_tasks", {})


def _markup_buttons(reply_markup):
    return [b.callback_data for row in reply_markup.inline_keyboard for b in row]


class TestKonkursCommand:
    @pytest.mark.asyncio
    async def test_sends_raffle_message_with_buttons(self, _reset_processor):
        bot = _FakeBot()
        msg = _FakeMessage(chat=_FakeChat(id=7), message_id=42)

        answer = await kp.process_konkurs_command(msg, bot)

        assert answer.is_reply is False
        assert len(bot.sent) == 1
        chat_id, text, markup = bot.sent[0]
        assert chat_id == 7
        assert "Долбаёб дня" in text
        assert _markup_buttons(markup) == ["konkurs:join:42", "konkurs:draw:42"]

    @pytest.mark.asyncio
    async def test_schedules_auto_close_task(self, _reset_processor):
        bot = _FakeBot()

        await kp.process_konkurs_command(_FakeMessage(chat=_FakeChat(id=7), message_id=42), bot)

        assert 42 in kp.__dict__["__auto_close_tasks"]


class TestKonkursJoin:
    @pytest.mark.asyncio
    async def test_join_adds_user_and_edits_message(self, _reset_processor):
        bot = _FakeBot()
        await kp.process_konkurs_command(_FakeMessage(chat=_FakeChat(id=7), message_id=42), bot)
        editable = _FakeEditableMessage(text="old")
        callback = _FakeCallbackQuery(
            data="konkurs:join:42",
            from_user=_FakeUser(first_name="Антон", id=11),
            message=editable,
        )

        await kp.process_konkurs_join(callback, bot)

        assert "Антон" in editable.edited_text
        assert "Участники:" in editable.edited_text
        assert callback.answers == [(None, False)]

    @pytest.mark.asyncio
    async def test_join_same_user_not_duplicated(self, _reset_processor):
        bot = _FakeBot()
        await kp.process_konkurs_command(_FakeMessage(chat=_FakeChat(id=7), message_id=42), bot)
        editable = _FakeEditableMessage(text="old")
        first = _FakeCallbackQuery(
            data="konkurs:join:42",
            from_user=_FakeUser(first_name="Антон", id=11),
            message=editable,
        )
        await kp.process_konkurs_join(first, bot)
        first_edit = editable.edited_text
        assert editable.edited_text.count("Антон") == 1

        second = _FakeCallbackQuery(
            data="konkurs:join:42",
            from_user=_FakeUser(first_name="Антон", id=11),
            message=editable,
        )
        await kp.process_konkurs_join(second, bot)

        # Повторное нажатие не редактирует сообщение (не было бы «message is not modified»),
        # а только отвечает пользователю.
        assert editable.edited_text == first_edit
        assert editable.edited_text.count("Антон") == 1
        assert second.answers == [("Вы уже участвуете в розыгрыше", False)]

    @pytest.mark.asyncio
    async def test_join_unknown_raffle_answers_not_found(self, _reset_processor):
        editable = _FakeEditableMessage(text="old")
        callback = _FakeCallbackQuery(
            data="konkurs:join:999",
            from_user=_FakeUser(first_name="Антон", id=11),
            message=editable,
        )

        await kp.process_konkurs_join(callback, _FakeBot())

        assert editable.edited_text == "old"
        assert callback.answers == [("Розыгрыш не найден (бот мог перезапуститься).", False)]


class TestKonkursDraw:
    @pytest.mark.asyncio
    async def test_draw_picks_winner_and_removes_buttons(self, _reset_processor, monkeypatch):
        bot = _FakeBot()
        await kp.process_konkurs_command(_FakeMessage(chat=_FakeChat(id=7), message_id=42), bot)
        editable = _FakeEditableMessage(text="old", reply_markup=object())
        join = _FakeCallbackQuery(
            data="konkurs:join:42",
            from_user=_FakeUser(first_name="Антон", id=11),
            message=editable,
        )
        await kp.process_konkurs_join(join, bot)

        monkeypatch.setattr("application.games.konkurs_service.random.choice", lambda seq: seq[0])
        draw = _FakeCallbackQuery(data="konkurs:draw:42", message=editable)

        await kp.process_konkurs_draw(draw, bot)

        assert "Долбаёб дня: Антон!" in editable.edited_text
        assert editable.edited_markup is None
        assert draw.answers == [(None, False)]

    @pytest.mark.asyncio
    async def test_draw_shows_username_tag(self, _reset_processor, monkeypatch):
        bot = _FakeBot()
        await kp.process_konkurs_command(_FakeMessage(chat=_FakeChat(id=7), message_id=42), bot)
        editable = _FakeEditableMessage(text="old", reply_markup=object())
        join = _FakeCallbackQuery(
            data="konkurs:join:42",
            from_user=_FakeUser(first_name="Антон", username="anton", id=11),
            message=editable,
        )
        await kp.process_konkurs_join(join, bot)

        monkeypatch.setattr("application.games.konkurs_service.random.choice", lambda seq: seq[0])
        draw = _FakeCallbackQuery(data="konkurs:draw:42", message=editable)

        await kp.process_konkurs_draw(draw, bot)

        assert "Долбаёб дня: Антон (@anton)!" in editable.edited_text

    @pytest.mark.asyncio
    async def test_draw_without_username_shows_name_only(self, _reset_processor, monkeypatch):
        bot = _FakeBot()
        await kp.process_konkurs_command(_FakeMessage(chat=_FakeChat(id=7), message_id=42), bot)
        editable = _FakeEditableMessage(text="old", reply_markup=object())
        join = _FakeCallbackQuery(
            data="konkurs:join:42",
            from_user=_FakeUser(first_name="Антон", username=None, id=11),
            message=editable,
        )
        await kp.process_konkurs_join(join, bot)

        monkeypatch.setattr("application.games.konkurs_service.random.choice", lambda seq: seq[0])
        draw = _FakeCallbackQuery(data="konkurs:draw:42", message=editable)

        await kp.process_konkurs_draw(draw, bot)

        assert "Долбаёб дня: Антон!" in editable.edited_text
        assert "@" not in editable.edited_text

    @pytest.mark.asyncio
    async def test_draw_without_participants(self, _reset_processor):
        bot = _FakeBot()
        await kp.process_konkurs_command(_FakeMessage(chat=_FakeChat(id=7), message_id=42), bot)
        editable = _FakeEditableMessage(text="old")
        draw = _FakeCallbackQuery(data="konkurs:draw:42", message=editable)

        await kp.process_konkurs_draw(draw, bot)

        assert "Никто не участвовал" in editable.edited_text
        assert draw.answers == [(None, False)]


class TestKonkursJoinAfterExpiry:
    @pytest.mark.asyncio
    async def test_join_rejected_when_expired(self, _reset_processor):
        bot = _FakeBot()
        await kp.process_konkurs_command(_FakeMessage(chat=_FakeChat(id=7), message_id=42), bot)
        service = kp.__dict__["__konkurs_service"]
        _expire(service, 42)
        editable = _FakeEditableMessage(text="old")
        callback = _FakeCallbackQuery(
            data="konkurs:join:42",
            from_user=_FakeUser(first_name="Антон", id=11),
            message=editable,
        )

        await kp.process_konkurs_join(callback, bot)

        assert editable.edited_text == "old"
        assert callback.answers == [("Конкурс завершён", False)]

    @pytest.mark.asyncio
    async def test_join_rejected_when_finished(self, _reset_processor):
        bot = _FakeBot()
        await kp.process_konkurs_command(_FakeMessage(chat=_FakeChat(id=7), message_id=42), bot)
        service = kp.__dict__["__konkurs_service"]
        service.draw(42)
        editable = _FakeEditableMessage(text="old")
        callback = _FakeCallbackQuery(
            data="konkurs:join:42",
            from_user=_FakeUser(first_name="Антон", id=11),
            message=editable,
        )

        await kp.process_konkurs_join(callback, bot)

        assert editable.edited_text == "old"
        assert callback.answers == [("Конкурс завершён", False)]


class TestKonkursAutoClose:
    @pytest.mark.asyncio
    async def test_auto_close_draws_winner_and_edits_message(self, _reset_processor, monkeypatch):
        bot = _FakeBot()
        service = kp.__dict__["__konkurs_service"]
        service.start(42)
        service.join(42, "user_1", "Антон", "anton")
        _expire(service, 42)

        monkeypatch.setattr("application.games.konkurs_service.random.choice", lambda seq: seq[0])
        await kp._auto_close(42, 7, 1000, bot)

        assert bot.edited == [(7, 1000, "🏆 Долбаёб дня: Антон (@anton)!")]
        assert service.is_finished(42) is True

    @pytest.mark.asyncio
    async def test_auto_close_with_no_participants(self, _reset_processor):
        bot = _FakeBot()
        service = kp.__dict__["__konkurs_service"]
        service.start(42)
        _expire(service, 42)

        await kp._auto_close(42, 7, 1000, bot)

        assert bot.edited == [(7, 1000, "🎲 Розыгрыш «Долбаёб дня»!\nНикто не участвовал — разыграть нечего.")]

    @pytest.mark.asyncio
    async def test_auto_close_skips_when_already_finished(self, _reset_processor):
        bot = _FakeBot()
        service = kp.__dict__["__konkurs_service"]
        service.start(42)
        service.join(42, "user_1", "Антон")
        service.draw(42)
        _expire(service, 42)

        await kp._auto_close(42, 7, 1000, bot)

        assert bot.edited == []