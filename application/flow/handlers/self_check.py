from aiogram.types import Message

from application.flow.message_handler import MessageHandler
from application.telegram_bot.bot_dto import BotAnswer


class SelfCheck(MessageHandler):
    __order = 0
    __description = "Реагировать только если упонимается имя бота"

    __my_name = ['sergey_trudovichkov_bot', 'серж', 'серг', 'сереж', 'серёж', 'серёг', 'серый', 'serg', 'serj', 'serej']

    def __init__(self):
        self.__self_triggers = set(self.__my_name)

    def check(self, msg: Message) -> bool:
        # Гейт: обработку прерываем, если сообщение не адресовано боту.
        return not self._is_self_addressed(msg)

    def handle(self, msg: Message, answer: BotAnswer) -> BotAnswer:
        answer.end_flow()
        return answer

    def _is_self_addressed(self, msg: Message) -> bool:
        return bool(msg.text) and any(word in msg.text.lower() for word in self.__self_triggers)

    def order(self) -> int:
        return self.__order

    def description(self) -> str:
        return self.__description