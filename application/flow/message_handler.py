from abc import ABC, abstractmethod

from aiogram.types import Message

from application.telegram_bot.bot_dto import BotAnswer


class MessageHandler(ABC):
    """Корневой интерфейс звена цепочки обработчиков.

    Каждое звено решает через ``check()``, должно ли оно обработать сообщение,
    и если да — выполняет обработку в ``handle()``, наполняя переданный ``BotAnswer``.
    """

    @abstractmethod
    def check(self, msg: Message) -> bool:
        """Возвращает True, если данное звено должно обработать сообщение."""

    @abstractmethod
    def handle(self, msg: Message, answer: BotAnswer) -> BotAnswer:
        """Обрабатывает сообщение и возвращает наполненный answer."""