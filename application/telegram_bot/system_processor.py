import asyncio

from aiogram import types

from application.datasource.entity.database_stats import CollectionStats, DatabaseStats
from application.datasource.repositories.database_stats_repository import DatabaseStatsRepository
from application.datasource.repositories.settings_repository import SettingsRepository
from application.flow.authorization_service import AuthorizationService
from application.flow.handler_chain import HandlerChain
from application.telegram_bot.bot_dto import BotAnswer
from application.telegram_bot.message_utils import get_user_id, format_bytes

__settings_repository: SettingsRepository
__database_stats_repository: DatabaseStatsRepository
__authorization_service: AuthorizationService
__public_handler_chain: HandlerChain


def init_system_processor(settings_repository,
                          database_stats_repository,
                          authorization_service,
                          public_handler_chain):
    global __settings_repository, __database_stats_repository, __authorization_service
    global __public_handler_chain
    __settings_repository = settings_repository
    __database_stats_repository = database_stats_repository
    __authorization_service = authorization_service
    __public_handler_chain = public_handler_chain


async def process_setting_info_command(msg: types.Message) -> BotAnswer:
    return await asyncio.to_thread(_build_settings_answer, __public_handler_chain)


def _build_settings_answer(public_handler_chain: HandlerChain) -> BotAnswer:
    answer = BotAnswer()
    text = "Настройки:\n"
    for handler in public_handler_chain.handlers:
        text = text + f'\t{handler.order()} : {handler.description()}\n'

    text = text + 'Поменять набор настроек командой -> /кто_нажмет_тот_обезьяна'
    answer.set_joke(text)
    return answer


async def process_db_stats_command(msg: types.Message) -> BotAnswer:
    bot_answer = BotAnswer()
    stats = await asyncio.to_thread(__database_stats_repository.get_database_stats)
    bot_answer.set_reply(_build_db_stats_answer(stats))
    return bot_answer


def _build_db_stats_answer(stats: DatabaseStats) -> str:
    lines = [
        "📊 Статистика БД:",
        f"Всего: {format_bytes(stats.total_size)}",
        "Коллекции:",
    ]
    for collection in sorted(stats.collections, key=lambda c: c.name):
        lines.append(f"  • {collection.name} — {format_bytes(collection.size)} ({collection.count} док.)")
    return "\n".join(lines)


async def process_set_error_chat_command(msg: types.Message) -> BotAnswer:
    bot_answer = BotAnswer()
    chat_id = msg.chat.id
    await asyncio.to_thread(__settings_repository.set_error_chat_id, chat_id)
    bot_answer.set_reply(f'Логи ошибок буду отправлять в этот чат (id: {chat_id})')
    return bot_answer


async def process_add_admin_command(msg: types.Message) -> BotAnswer:
    """Назначает пользователя администратором по глобальному токену."""
    bot_answer = BotAnswer()
    token = AuthorizationService.extract_token(msg.text)
    if not token:
        bot_answer.set_reply("Использование: /add_admin <токен>")
        return bot_answer

    user_id = get_user_id(msg)
    granted = await asyncio.to_thread(__authorization_service.add_admin, user_id, token)
    if granted:
        bot_answer.set_reply("Вы добавлены в администраторы")
    else:
        bot_answer.set_reply("Неверный токен")
    return bot_answer


def get_error_chat_id() -> int:
    return __settings_repository.get_error_chat_id()