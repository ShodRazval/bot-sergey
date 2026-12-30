import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import ErrorEvent, Message

from application.telegram_bot.bot_dto import BotAnswer
from application.telegram_bot.authorization_middleware import AuthorizationMiddleware
from application.telegram_bot.bot_processor import process_private_chat_message, process_public_chat_message, \
    process_start_command, process_stats_command, process_setting_info_command, \
    process_set_error_chat_command, process_add_admin_command, process_bigger_command, \
    process_balls_command, get_error_chat_id
from application.telegram_bot.jokes_processor import process_new_jokes

__bot_token = os.environ.get('API_TOKEN')

__bot = Bot(token=__bot_token)
dp = Dispatcher()

dp.message.middleware(AuthorizationMiddleware())

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger('serega')


@dp.message(CommandStart())
async def start_command(msg: Message):
    await reply(msg=msg, answer=await process_start_command(msg))


@dp.message(Command('stats'))
async def stats_command(msg: Message):
    await reply(msg=msg, answer=await process_stats_command(msg=msg))


@dp.message(Command('bigger'))
async def bigger_command(msg: Message):
    await reply(msg=msg, answer=await process_bigger_command(msg=msg))


@dp.message(Command('balls'))
async def balls_command(msg: Message):
    await reply(msg=msg, answer=await process_balls_command(msg=msg))


@dp.message(Command('settings_info'))
async def settings_info_command(msg: Message):
    await reply(msg=msg, answer=await process_setting_info_command(msg=msg))


@dp.message(Command('set_error_chat'))
async def set_error_chat_command(msg: Message):
    await reply(msg=msg, answer=await process_set_error_chat_command(msg=msg))


@dp.message(Command('add_admin'))
async def add_admin_command(msg: Message):
    await reply(msg=msg, answer=await process_add_admin_command(msg=msg))


@dp.message(Command('add_new_jokes'), F.document)
async def add_new_jokes(msg: Message):
    await reply(msg=msg, answer=await process_new_jokes(msg=msg, bot=__bot))


@dp.message(F.document, F.media_group_id.is_not(None))
async def add_new_jokes_group(msg: Message):
    await reply(msg=msg, answer=await process_new_jokes(msg=msg, bot=__bot))


@dp.message(F.chat.type == "private")
async def private_chat_message(msg: Message):
    await reply(msg=msg, answer=await process_private_chat_message(msg))


@dp.message(F.chat.type != "private")
async def public_chat_message(msg: Message):
    await reply(msg=msg, answer=await process_public_chat_message(msg))


@dp.errors()
async def errors_handler(event: ErrorEvent):
    logger.exception("Cause exception %s in update %s", event.exception, event.update)
    await _send_error_to_error_chat(event)
    return True


async def _send_error_to_error_chat(event: ErrorEvent):
    error_chat_id = await asyncio.to_thread(get_error_chat_id)
    if not error_chat_id:
        return

    error_text = (
        f"⚠️ Ошибка в боте:\n"
        f"{type(event.exception).__name__}: {event.exception}\n\n"
        f"Update type: {event.update.event_type}"
    )
    try:
        await __bot.send_message(chat_id=error_chat_id, text=error_text[:4096])
    except Exception:
        logger.exception("Не удалось отправить лог ошибки в чат %s", error_chat_id)


async def reply(msg: Message, answer: BotAnswer):
    if answer.is_reply:
        await msg.answer(answer.reply_text)
    if answer.is_joke:
        await __bot.send_message(chat_id=msg.chat.id, text=answer.joke_text)


def run_bot():
    logger.info("======================================\n" +
                "                              Bot-Sergey\n" +
                "================================================================================")
    dp.run_polling(__bot)