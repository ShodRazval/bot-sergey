import asyncio
import logging
import random
from datetime import datetime

from aiogram import types, Bot

from application.datasource.repositories.jokes_repository import JokesRepository
from application.datasource.repositories.settings_repository import SettingsRepository
from application.datasource.repositories.users_stats_repository import UserStatsRepository
from application.datasource.repositories.words_repository import WordsRepository
from application.flow.authorization_service import AuthorizationService
from application.flow.flow_service import FlowService
from application.telegram_bot.bot_dto import BotAnswer
from application.telegram_bot.message_utils import get_user_id, get_user_first_name, get_word_form

__joke_repository: JokesRepository
__users_repository: UserStatsRepository
__words_repository: WordsRepository
__settings_repository: SettingsRepository
__authorization_service: AuthorizationService

joke_triggers = set()
greet_triggers = set()
foul_lang_triggers = set()
__my_name = ['серж', 'серг', 'serg', 'сереж', 'серёж', 'серый', 'serj', 'serej']

last_time_joke = datetime.now()

__logger = logging.getLogger('serega')

__flow_service: FlowService


def init_processor(jokes_repository,
                   users_repository,
                   words_repository,
                   settings_repository,
                   flow_service,
                   authorization_service):
    global __joke_repository, __users_repository, __words_repository, __settings_repository, __flow_service
    global __authorization_service
    __joke_repository = jokes_repository
    __users_repository = users_repository
    __words_repository = words_repository
    __settings_repository = settings_repository
    __flow_service = flow_service
    __authorization_service = authorization_service

    for joke in __words_repository.get_joke_triggers():
        joke_triggers.add(joke)
    for greed in __words_repository.get_greet_triggers():
        greet_triggers.add(greed)
    for foul in __words_repository.get_foul_triggers():
        foul_lang_triggers.add(foul)


async def process_public_chat_message(msg: types.Message) -> BotAnswer:
    global __flow_service
    return await asyncio.to_thread(__flow_service.handle, msg)


async def process_private_chat_message(msg: types.Message) -> BotAnswer:
    bot_answer = BotAnswer()
    if not msg.text:
        return bot_answer

    user_first_name = get_user_first_name(msg)

    if any(word in msg.text.lower() for word in foul_lang_triggers):
        await asyncio.to_thread(__users_repository.fuck_off_inc, get_user_id(msg))
        bot_answer.set_reply(f'Пошел нахуй, {user_first_name}!')
        return bot_answer
    if any(word in msg.text.lower() for word in greet_triggers):
        bot_answer.set_reply(f'Здарова, {user_first_name}!')
    if any(word in msg.text.lower() for word in joke_triggers):
        joke_text = await asyncio.to_thread(__joke_repository.get_random_joke)
        bot_answer.set_joke(joke_text)
    return bot_answer


async def process_start_command(msg: types.Message) -> BotAnswer:
    bot_answer = BotAnswer()
    user_name = get_user_first_name(msg)
    user_id = get_user_id(msg)

    await asyncio.to_thread(__users_repository.fuck_off_inc, user_id)
    bot_answer.set_reply(f'Отъебись, {user_name}!')
    return bot_answer


async def process_setting_info_command(msg: types.Message) -> BotAnswer:
    global __flow_service
    return await asyncio.to_thread(__flow_service.get_current_flow, msg)


async def process_stats_command(msg: types.Message) -> BotAnswer:
    bot_answer = BotAnswer()
    user_name = get_user_first_name(msg)
    user_id = get_user_id(msg)

    fuck_off_count = await asyncio.to_thread(__users_repository.find_user, user_id)
    bot_answer.set_reply(f'{user_name}, сходило нахуй {fuck_off_count} {get_word_form(fuck_off_count)}!')
    if random.randint(1, 10) == 1:
        bot_answer.set_joke(f'\"сходило\" потому что гендерно нейтрально')
    return bot_answer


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


async def _verify_user(msg: types.Message) -> bool:
    """True, если пользователь — администратор (через AuthorizationService)."""
    user_id = get_user_id(msg)
    return await asyncio.to_thread(__authorization_service.verify, user_id)


def _what_about_joke(answer: BotAnswer):
    global last_time_joke
    delta = datetime.now() - last_time_joke
    total_hours = delta.total_seconds() / 60 / 60
    random_value = random.randint(1, 10)
    if total_hours > 1 and random_value > 5:
        last_time_joke = datetime.now()
        answer.set_joke(__joke_repository.get_random_joke())
