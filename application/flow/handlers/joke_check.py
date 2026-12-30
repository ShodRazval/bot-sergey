from aiogram.types import Message

from application.datasource.repositories.jokes_repository import JokesRepository
from application.datasource.repositories.words_repository import WordsRepository
from application.flow.message_handler import MessageHandler
from application.telegram_bot.bot_dto import BotAnswer


class JokeCheck(MessageHandler):
    __order = 1
    __description = "Проверяет наличие тригера на анекдот"

    __joke_repository: JokesRepository

    def __init__(self, jokes_repository: JokesRepository, words_repository: WordsRepository):
        self.__joke_repository = jokes_repository
        self.__joke_triggers = set(words_repository.get_joke_triggers())

    def check(self, msg: Message) -> bool:
        return bool(msg.text) and any(word in msg.text.lower() for word in self.__joke_triggers)

    def handle(self, msg: Message, answer: BotAnswer) -> BotAnswer:
        answer.set_joke(self.__joke_repository.get_random_joke())
        return answer

    def order(self) -> int:
        return self.__order

    def description(self) -> str:
        return self.__description