import re

from aiogram.types import Message

from application.flow.message_handler import MessageHandler
from application.telegram_bot.bot_dto import BotAnswer
from application.telegram_bot.message_utils import get_user_first_name, get_user_id


class FoulLangHandler(MessageHandler):
    """Реагирует на мат/оскорбления: увеличивает счётчик и отвечает.

    Триггеры мата — regex-паттерны (см. init_foul_lang_trigers в
    words_repository), поэтому поиск идёт через re.search, а не подстрокой.
    """

    def __init__(self, users_repository, foul_triggers):
        self._users_repository = users_repository
        self._foul_triggers = [
            re.compile(pattern, re.IGNORECASE) for pattern in foul_triggers
        ]

    def check(self, msg: Message) -> bool:
        if not msg.text:
            return False
        return any(pattern.search(msg.text) for pattern in self._foul_triggers)

    def handle(self, msg: Message, answer: BotAnswer) -> BotAnswer:
        self._users_repository.fuck_off_inc(get_user_id(msg))
        answer.set_reply(f'Пошел нахуй, {get_user_first_name(msg)}!')
        answer.end_flow()
        return answer