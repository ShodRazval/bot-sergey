from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from application.telegram_bot.bot_dto import reply
from application.telegram_bot.konkurs_processor import (
    CALLBACK_DRAW,
    CALLBACK_JOIN,
    CALLBACK_PREFIX,
    process_konkurs_command,
    process_konkurs_draw,
    process_konkurs_join,
)


def register_konkurs_commands(dp: Dispatcher, bot: Bot):
    """Регистрирует команду /konkurs и callback-обработчики её кнопок."""

    @dp.message(Command('konkurs'))
    async def konkurs_command(msg: Message):
        await reply(msg, await process_konkurs_command(msg, bot), bot)

    @dp.callback_query(F.data.startswith(f'{CALLBACK_PREFIX}:{CALLBACK_JOIN}:'))
    async def konkurs_join(callback: CallbackQuery):
        await process_konkurs_join(callback, bot)

    @dp.callback_query(F.data.startswith(f'{CALLBACK_PREFIX}:{CALLBACK_DRAW}:'))
    async def konkurs_draw(callback: CallbackQuery):
        await process_konkurs_draw(callback, bot)