from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message

from application.telegram_bot.bot_dto import reply
from application.telegram_bot.jokes_processor import process_new_jokes
from application.telegram_bot.system_processor import (
    process_setting_info_command,
    process_set_error_chat_command,
    process_db_stats_command,
    process_add_admin_command,
)


def register_system_commands(dp: Dispatcher, bot: Bot):
    """Регистрирует системные/админ-команды бота на общем диспетчере."""

    @dp.message(Command('settings_info'))
    async def settings_info_command(msg: Message):
        await reply(msg, await process_setting_info_command(msg), bot)

    @dp.message(Command('db_stats'))
    async def db_stats_command(msg: Message):
        await reply(msg, await process_db_stats_command(msg), bot)

    @dp.message(Command('set_error_chat'))
    async def set_error_chat_command(msg: Message):
        await reply(msg, await process_set_error_chat_command(msg), bot)

    @dp.message(Command('add_admin'))
    async def add_admin_command(msg: Message):
        await reply(msg, await process_add_admin_command(msg), bot)

    @dp.message(Command('add_new_jokes'), F.document)
    async def add_new_jokes(msg: Message):
        await reply(msg, await process_new_jokes(msg=msg, bot=bot), bot)

    @dp.message(F.document, F.media_group_id.is_not(None))
    async def add_new_jokes_group(msg: Message):
        await reply(msg, await process_new_jokes(msg=msg, bot=bot), bot)