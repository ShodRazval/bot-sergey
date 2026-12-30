from aiogram.types import Message

from application.flow.message_handler import MessageHandler
from application.telegram_bot.bot_dto import BotAnswer


class JokeHandler(MessageHandler):
    """Возвращает случайный анекдот при наличии триггера в сообщении."""

    def __init__(self, jokes_repository, joke_triggers):
        self._jokes_repository = jokes_repository
        self._joke_triggers = set(joke_triggers)

    def check(self, msg: Message) -> bool:
        return bool(msg.text) and any(word in msg.text.lower() for word in self._joke_triggers)

    def handle(self, msg: Message, answer: BotAnswer) -> BotAnswer:
        answer.set_joke(self._jokes_repository.get_random_joke())
        return answer