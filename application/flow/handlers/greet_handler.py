from aiogram.types import Message

from application.flow.message_handler import MessageHandler
from application.telegram_bot.bot_dto import BotAnswer
from application.telegram_bot.message_utils import get_user_first_name


class GreetHandler(MessageHandler):
    """Отвечает на приветствие."""

    def __init__(self, greet_triggers):
        self._greet_triggers = set(greet_triggers)

    def check(self, msg: Message) -> bool:
        return bool(msg.text) and any(word in msg.text.lower() for word in self._greet_triggers)

    def handle(self, msg: Message, answer: BotAnswer) -> BotAnswer:
        answer.set_reply(f'Здарова, {get_user_first_name(msg)}!')
        return answer