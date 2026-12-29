import pytest

from application.flow.handlers.joke_check import JokeCheck
from application.flow.handlers.self_check import SelfCheck
from application.telegram_bot.bot_dto import BotAnswer


class _FakeWordsRepository:
    def __init__(self, joke_triggers=None):
        self._joke_triggers = joke_triggers or []

    def get_joke_triggers(self):
        return self._joke_triggers


class _FakeJokesRepository:
    def get_random_joke(self):
        return "Анекдот"


class _FakeMessage:
    def __init__(self, text=None):
        self.text = text


class TestSelfCheckNoText:
    def test_no_text_ends_flow(self):
        check = SelfCheck()
        answer = BotAnswer()

        check.handle(_FakeMessage(text=None), answer)

        assert answer.is_end_check() is True
        assert answer.is_reply is False
        assert answer.is_joke is False


class TestJokeCheckNoText:
    def test_no_text_does_not_set_joke(self):
        check = JokeCheck(
            jokes_repository=_FakeJokesRepository(),
            words_repository=_FakeWordsRepository(joke_triggers=["анек"]),
        )
        answer = BotAnswer()

        check.handle(_FakeMessage(text=None), answer)

        assert answer.is_joke is False
        assert answer.is_reply is False


class TestJokeCheckWithText:
    def test_matching_trigger_sets_joke(self):
        check = JokeCheck(
            jokes_repository=_FakeJokesRepository(),
            words_repository=_FakeWordsRepository(joke_triggers=["анек"]),
        )
        answer = BotAnswer()

        check.handle(_FakeMessage(text="Расскажи анекдот"), answer)

        assert answer.is_joke is True
        assert answer.joke_text == "Анекдот"


class TestSelfCheckWithName:
    def test_name_mention_does_not_end_flow(self):
        check = SelfCheck()
        answer = BotAnswer()

        check.handle(_FakeMessage(text="привет, серёж"), answer)

        assert answer.is_end_check() is False