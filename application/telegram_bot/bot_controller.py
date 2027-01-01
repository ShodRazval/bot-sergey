import asyncio
import logging
import os
import time

from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramNetworkError
from aiogram.filters import Command, CommandStart
from aiogram.types import ErrorEvent, Message

from application.telegram_bot.bot_dto import reply
from application.telegram_bot.authorization_middleware import AuthorizationMiddleware
from application.telegram_bot.bot_processor import process_private_chat_message, process_public_chat_message, \
    process_start_command, process_stats_command, process_bigger_command, \
    process_balls_command
from application.telegram_bot.konkurs_controller import register_konkurs_commands
from application.telegram_bot.system_controller import register_system_commands
from application.telegram_bot.system_processor import get_error_chat_id

__bot_token = os.environ.get('API_TOKEN')

__bot = Bot(token=__bot_token)
dp = Dispatcher()

dp.message.middleware(AuthorizationMiddleware())

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger('serega')

register_system_commands(dp, __bot)
register_konkurs_commands(dp, __bot)

@dp.message(CommandStart())
async def start_command(msg: Message):
    await reply(msg, await process_start_command(msg), __bot)


@dp.message(Command('stats'))
async def stats_command(msg: Message):
    await reply(msg, await process_stats_command(msg=msg), __bot)


@dp.message(Command('bigger'))
async def bigger_command(msg: Message):
    await reply(msg, await process_bigger_command(msg=msg), __bot)


@dp.message(Command('balls'))
async def balls_command(msg: Message):
    await reply(msg, await process_balls_command(msg=msg), __bot)

@dp.message(F.chat.type == "private")
async def private_chat_message(msg: Message):
    await reply(msg, await process_private_chat_message(msg), __bot)


@dp.message(F.chat.type != "private")
async def public_chat_message(msg: Message):
    await reply(msg, await process_public_chat_message(msg), __bot)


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


def run_bot():
    logger.info("======================================\n" +
                "                              Bot-Sergey\n" +
                "================================================================================")
    retry_delay_sec = int(os.environ.get('BOT_RETRY_DELAY_SEC', '10'))
    while True:
        try:
            dp.run_polling(__bot)
            # run_polling возвращается без исключения только при штатной остановке (SIGINT/SIGTERM)
            logger.warning("Polling stopped. Бот остановлен штатно.")
            return
        except TelegramNetworkError as exc:
            logger.error(
                "Сетевая ошибка при polling (%s). Повтор через %s сек...",
                exc, retry_delay_sec,
            )
            time.sleep(retry_delay_sec)