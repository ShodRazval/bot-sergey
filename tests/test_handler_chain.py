import pytest

from application.flow.handler_chain import HandlerChain
from application.flow.handlers.foul_lang_handler import FoulLangHandler
from application.flow.handlers.greet_handler import GreetHandler
from application.flow.handlers.joke_handler import JokeHandler
from application.flow.message_handler import MessageHandler
from application.telegram_bot.bot_dto import BotAnswer


class _FakeUser:
    def __init__(self, first_name="Тест", username=None, id=1, last_name=None):
        self.first_name = first_name
        self.username = username
        self.id = id
        self.last_name = last_name


class _FakeMessage:
    def __init__(self, text=None, from_user=None):
        self.text = text
        self.from_user = from_user or _FakeUser()


class _FakeUsersRepository:
    def __init__(self):
        self.inc_calls = []

    def fuck_off_inc(self, user_id):
        self.inc_calls.append(user_id)


class _FakeJokesRepository:
    def get_random_joke(self):
        return "Анекдот"


class TestMessageHandlerInterface:
    def test_is_abstract(self):
        with pytest.raises(TypeError):
            MessageHandler()


class TestFoulLangHandler:
    def test_check_true_on_match(self):
        handler = FoulLangHandler(_FakeUsersRepository(), ["пидор"])
        assert handler.check(_FakeMessage(text="Ты пидор")) is True

    def test_check_false_without_match(self):
        handler = FoulLangHandler(_FakeUsersRepository(), ["пидор"])
        assert handler.check(_FakeMessage(text="Добрый вечер")) is False

    def test_check_false_without_text(self):
        handler = FoulLangHandler(_FakeUsersRepository(), ["пидор"])
        assert handler.check(_FakeMessage(text=None)) is False

    def test_check_matches_regex_pattern(self):
        """Триггеры мата — regex-паттерны: 'бля[дт]' матчит 'блядь' и 'блят'."""
        handler = FoulLangHandler(_FakeUsersRepository(), ["бля[дт]"])

        assert handler.check(_FakeMessage(text="ну ты и блядь")) is True
        assert handler.check(_FakeMessage(text="ну ты и блят")) is True
        assert handler.check(_FakeMessage(text="ну ты и бля")) is False

    def test_handle_increments_counter_and_ends_flow(self):
        users = _FakeUsersRepository()
        handler = FoulLangHandler(users, ["пидор"])
        answer = BotAnswer()

        handler.handle(_FakeMessage(text="Ты пидор"), answer)

        assert len(users.inc_calls) == 1
        assert answer.is_reply is True
        assert "Пошел нахуй" in answer.reply_text
        assert answer.is_end_check() is True


class TestGreetHandler:
    def test_handle_sets_reply(self):
        handler = GreetHandler(["прив"])
        answer = BotAnswer()

        handler.handle(_FakeMessage(text="Привет"), answer)

        assert answer.is_reply is True
        assert "Здарова" in answer.reply_text
        assert answer.is_end_check() is False


class TestJokeHandler:
    def test_handle_sets_joke(self):
        handler = JokeHandler(_FakeJokesRepository(), ["анек"])
        answer = BotAnswer()

        handler.handle(_FakeMessage(text="Расскажи анек"), answer)

        assert answer.is_joke is True
        assert answer.joke_text == "Анекдот"


class TestHandlerChain:
    def test_runs_all_matching_handlers(self):
        users = _FakeUsersRepository()
        chain = HandlerChain([
            GreetHandler(["прив"]),
            JokeHandler(_FakeJokesRepository(), ["анек"]),
        ])
        answer = BotAnswer()

        chain.handle(_FakeMessage(text="прив, анек"), answer)

        assert answer.is_reply is True
        assert answer.is_joke is True

    def test_skips_non_matching_handlers(self):
        chain = HandlerChain([JokeHandler(_FakeJokesRepository(), ["анек"])])
        answer = BotAnswer()

        chain.handle(_FakeMessage(text="привет"), answer)

        assert answer.is_joke is False

    def test_stops_after_ended_flow(self):
        users = _FakeUsersRepository()
        chain = HandlerChain([
            FoulLangHandler(users, ["пидор"]),
            GreetHandler(["прив"]),
            JokeHandler(_FakeJokesRepository(), ["анек"]),
        ])
        answer = BotAnswer()

        chain.handle(_FakeMessage(text="пидор прив анек"), answer)

        assert answer.is_reply is True
        assert "Пошел нахуй" in answer.reply_text
        assert answer.is_joke is False

    def test_no_text_matches_nothing(self):
        chain = HandlerChain([
            GreetHandler(["прив"]),
            JokeHandler(_FakeJokesRepository(), ["анек"]),
            FoulLangHandler(_FakeUsersRepository(), ["пидор"]),
        ])
        answer = BotAnswer()

        chain.handle(_FakeMessage(text=None), answer)

        assert answer.is_reply is False
        assert answer.is_joke is False
        assert answer.is_end_check() is False