from aiogram.types import Message

from application.flow.message_handler import MessageHandler
from application.telegram_bot.bot_dto import BotAnswer


class HandlerChain:
    """Цепочка обработчиков: последовательно прогоняет звенья по сообщению.

    Звено обрабатывает сообщение, только если его ``check()`` вернул True.
    Цепочка прерывается, если звено пометило обработку завершённой
    (``answer.end_flow()``).
    """

    def __init__(self, handlers: list[MessageHandler]):
        self._handlers = list(handlers)

    @property
    def handlers(self) -> list[MessageHandler]:
        return list(self._handlers)

    def handle(self, msg: Message, answer: BotAnswer) -> BotAnswer:
        for handler in self._handlers:
            if not handler.check(msg):
                continue
            handler.handle(msg, answer)
            if answer.is_end_check():
                break
        return answer