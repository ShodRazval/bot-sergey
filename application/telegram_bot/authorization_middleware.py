from collections.abc import Awaitable, Callable
from typing import Any, cast

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from application.telegram_bot.bot_processor import _verify_user

# Команды, требующие прав администратора. Добавляй новые защищённые команды сюда.
# /add_admin — точка входа и не защищается (для назначения админа нужен лишь токен).
AUTHORIZED_COMMANDS = {"settings_info", "set_error_chat", "add_new_jokes", "db_stats"}


class AuthorizationMiddleware(BaseMiddleware):
    """Проверяет авторизацию до запуска защищённых команд.

    Неавторизованный пользователь получает отказ и хэндлер не вызывается.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        message = cast(Message, event)
        command = _extract_command(message.text)
        if command in AUTHORIZED_COMMANDS and not await _verify_user(message):
            await message.answer("Твой батя пидор, сынок")
            return None
        return await handler(event, data)


def _extract_command(text: str|None) -> str:
    """Возвращает команду из текста без слеша и суффикса бота."""
    if not text:
        return ""
    return text.split()[0].lstrip("/").split("@")[0]