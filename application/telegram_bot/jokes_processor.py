import asyncio
import logging
import os

from aiogram import types, Bot

from application.flow.jokes_processing_service import JokesProcessingService
from application.telegram_bot.bot_dto import BotAnswer
from application.telegram_bot.bot_processor import _verify_user

__jokes_processing_service: JokesProcessingService

supported_file_extension = '.html'

# Документы, присланные одним альбомом (media group), Telegram доставляет
# отдельными сообщениями с общим media_group_id. Копим их здесь, чтобы
# обработать все сразу одной пачкой.
__new_jokes_group_buffer: dict[str, dict] = {}
__new_jokes_group_tasks: dict[str, asyncio.Task] = {}

# Задержка перед обработкой собранного альбома: все сообщения группы приходят
# в одном батче апдейтов, поэтому выдержка в пару секунд гарантирует, что мы
# успели собрать все документы.
MEDIA_GROUP_FLUSH_DELAY_SEC = 1.5

__logger = logging.getLogger('serega')


def init_jokes_processor(jokes_processing_service):
    global __jokes_processing_service
    __jokes_processing_service = jokes_processing_service


async def process_new_jokes(msg: types.Message, bot: Bot) -> BotAnswer:
    bot_answer = BotAnswer()

    if not msg.document:
        return bot_answer

    media_group_id = msg.media_group_id

    # Авторизация проверяется до любой обработки. В альбоме команду/токен несёт
    # только первое сообщение группы, поэтому статус доступа запоминается в буфере.
    authorized = await _verify_user(msg)

    # Одиночный документ — обрабатываем сразу, но только после авторизации.
    if not media_group_id:
        if not authorized:
            bot_answer.set_reply("Твой батя пидор, сынок")
            return bot_answer
        return await _process_documents([(msg.document.file_id, msg.document.file_name)], bot)

    # Документ из альбома. Последующие сообщения группы добавляем в копилку,
    # только если группа авторизована; неавторизованной уже ответили отказом.
    if media_group_id in __new_jokes_group_buffer:
        group = __new_jokes_group_buffer[media_group_id]
        if group["authorized"]:
            group["documents"].append((msg.document.file_id, msg.document.file_name))
        return bot_answer

    # Первое сообщение альбома — задаём статус доступа для всей группы.
    if not authorized:
        bot_answer.set_reply("Твой батя пидор, сынок")
        __new_jokes_group_buffer[media_group_id] = {"authorized": False}
        __new_jokes_group_tasks[media_group_id] = asyncio.create_task(_flush_media_group(media_group_id, bot))
        return bot_answer

    __new_jokes_group_buffer[media_group_id] = {
        "authorized": True,
        "documents": [(msg.document.file_id, msg.document.file_name)],
        "chat_id": msg.chat.id,
    }
    __new_jokes_group_tasks[media_group_id] = asyncio.create_task(_flush_media_group(media_group_id, bot))

    return bot_answer


async def _flush_media_group(media_group_id: str, bot: Bot) -> None:
    """Обрабатывает собранный альбом документов и отправляет один ответ в чат."""
    await asyncio.sleep(MEDIA_GROUP_FLUSH_DELAY_SEC)

    group = __new_jokes_group_buffer.pop(media_group_id, None)
    __new_jokes_group_tasks.pop(media_group_id, None)
    if not group:
        return

    # Неавторизованной группе отказ уже отправлен из первого сообщения —
    # здесь только чистим буфер, ничего не обрабатываем.
    if not group.get("authorized"):
        return

    try:
        answer = await _process_documents(group["documents"], bot)
        if answer.is_reply:
            await bot.send_message(chat_id=group["chat_id"], text=answer.reply_text)
    except Exception:
        __logger.exception("Не удалось обработать альбом анекдотов %s", media_group_id)


async def _process_documents(documents, bot: Bot) -> BotAnswer:
    """Скачивает переданные документы и отдаёт их в сервис обработки одной пачкой."""
    files = []
    for file_id, file_name in documents:
        if not is_supported_file_extension(file_name):
            continue
        files.append(await bot.download(file=file_id))
    return await asyncio.to_thread(__jokes_processing_service.process_files, files)


def is_supported_file_extension(file_name: str) -> bool:
    extension = os.path.splitext(file_name)[1]
    if file_name.find(extension):
        return True
    return False