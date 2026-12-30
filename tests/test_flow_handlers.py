import pytest

from application.flow.handler_chain import HandlerChain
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


class TestSelfCheck:
    def test_check_true_when_not_self_addressed(self):
        assert SelfCheck().check(_FakeMessage(text="привет, мир")) is True

    def test_check_false_when_self_addressed(self):
        assert SelfCheck().check(_FakeMessage(text="привет, серёж")) is False

    def test_check_true_without_text(self):
        assert SelfCheck().check(_FakeMessage(text=None)) is True

    def test_handle_ends_flow(self):
        check = SelfCheck()
        answer = BotAnswer()

        check.handle(_FakeMessage(text="любое"), answer)

        assert answer.is_end_check() is True
        assert answer.is_reply is False
        assert answer.is_joke is False


class TestJokeCheck:
    def test_check_true_with_trigger(self):
        check = JokeCheck(
            jokes_repository=_FakeJokesRepository(),
            words_repository=_FakeWordsRepository(joke_triggers=["анек"]),
        )

        assert check.check(_FakeMessage(text="Расскажи анекдот")) is True

    def test_check_false_without_trigger(self):
        check = JokeCheck(
            jokes_repository=_FakeJokesRepository(),
            words_repository=_FakeWordsRepository(joke_triggers=["анек"]),
        )

        assert check.check(_FakeMessage(text="привет")) is False

    def test_check_false_without_text(self):
        check = JokeCheck(
            jokes_repository=_FakeJokesRepository(),
            words_repository=_FakeWordsRepository(joke_triggers=["анек"]),
        )

        assert check.check(_FakeMessage(text=None)) is False

    def test_handle_sets_joke(self):
        check = JokeCheck(
            jokes_repository=_FakeJokesRepository(),
            words_repository=_FakeWordsRepository(joke_triggers=["анек"]),
        )
        answer = BotAnswer()

        check.handle(_FakeMessage(text="Расскажи анекдот"), answer)

        assert answer.is_joke is True
        assert answer.joke_text == "Анекдот"


class TestPublicHandlerChain:
    def _chain(self):
        return HandlerChain([
            SelfCheck(),
            JokeCheck(
                jokes_repository=_FakeJokesRepository(),
                words_repository=_FakeWordsRepository(joke_triggers=["анек"]),
            ),
        ])

    def test_joke_fires_when_self_addressed_with_trigger(self):
        answer = BotAnswer()

        self._chain().handle(_FakeMessage(text="привет, серёж, анек"), answer)

        assert answer.is_joke is True

    def test_no_joke_when_not_self_addressed(self):
        answer = BotAnswer()

        self._chain().handle(_FakeMessage(text="привет, анек"), answer)

        assert answer.is_joke is False
        assert answer.is_end_check() is True

    def test_no_joke_without_text(self):
        answer = BotAnswer()

        self._chain().handle(_FakeMessage(text=None), answer)

        assert answer.is_joke is False