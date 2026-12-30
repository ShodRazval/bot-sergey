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
from application.flow.handler_chain import HandlerChain
from application.flow.handlers.foul_lang_handler import FoulLangHandler
from application.flow.handlers.greet_handler import GreetHandler
from application.flow.handlers.joke_handler import JokeHandler
from application.games.balls_service import BallsService, format_ball
from application.games.bigger_service import BiggerService
from application.telegram_bot.bot_dto import BotAnswer
from application.telegram_bot.message_utils import get_user_id, get_user_first_name, get_word_form

__joke_repository: JokesRepository
__users_repository: UserStatsRepository
__words_repository: WordsRepository
__settings_repository: SettingsRepository
__authorization_service: AuthorizationService
__bigger_service: BiggerService
__balls_service: BallsService

last_time_joke = datetime.now()

__logger = logging.getLogger('serega')

__public_handler_chain: HandlerChain

__private_handler_chain: HandlerChain


def init_processor(jokes_repository,
                   users_repository,
                   words_repository,
                   settings_repository,
                   public_handler_chain,
                   authorization_service,
                   bigger_service,
                   balls_service):
    global __joke_repository, __users_repository, __words_repository, __settings_repository
    global __authorization_service, __public_handler_chain, __private_handler_chain, __bigger_service
    global __balls_service
    __joke_repository = jokes_repository
    __users_repository = users_repository
    __words_repository = words_repository
    __settings_repository = settings_repository
    __public_handler_chain = public_handler_chain
    __authorization_service = authorization_service
    __bigger_service = bigger_service
    __balls_service = balls_service

    __private_handler_chain = HandlerChain([
        FoulLangHandler(users_repository, __words_repository.get_foul_triggers()),
        GreetHandler(__words_repository.get_greet_triggers()),
        JokeHandler(jokes_repository, __words_repository.get_joke_triggers()),
    ])


async def process_public_chat_message(msg: types.Message) -> BotAnswer:
    if not msg.text:
        return BotAnswer()
    return await asyncio.to_thread(__public_handler_chain.handle, msg, BotAnswer())


async def process_private_chat_message(msg: types.Message) -> BotAnswer:
    if not msg.text:
        return BotAnswer()
    return await asyncio.to_thread(__private_handler_chain.handle, msg, BotAnswer())


async def process_start_command(msg: types.Message) -> BotAnswer:
    bot_answer = BotAnswer()
    user_name = get_user_first_name(msg)
    user_id = get_user_id(msg)

    await asyncio.to_thread(__users_repository.fuck_off_inc, user_id)
    bot_answer.set_reply(f'Отъебись, {user_name}!')
    return bot_answer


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


async def process_stats_command(msg: types.Message) -> BotAnswer:
    bot_answer = BotAnswer()
    user_name = get_user_first_name(msg)
    user_id = get_user_id(msg)

    fuck_off_count = await asyncio.to_thread(__users_repository.find_user, user_id)
    dick_length = await asyncio.to_thread(__users_repository.get_dick_length, user_id)
    ball_r = await asyncio.to_thread(__users_repository.get_ball_r, user_id)
    ball_l = await asyncio.to_thread(__users_repository.get_ball_l, user_id)
    bot_answer.set_reply(
        f'{user_name}, сходило нахуй {fuck_off_count} {get_word_form(fuck_off_count)}!\n'
        f'Текущий размер: {dick_length:.1f} см\n'
        f'Яйца: левое {format_ball(ball_l)} | правое {format_ball(ball_r)}'
    )
    if random.randint(1, 10) == 1:
        bot_answer.set_joke(f'\"сходило\" потому что гендерно нейтрально')
    return bot_answer


async def process_bigger_command(msg: types.Message) -> BotAnswer:
    bot_answer = BotAnswer()
    user_name = get_user_first_name(msg)
    user_id = get_user_id(msg)
    bot_answer.set_reply(await asyncio.to_thread(__bigger_service.handle, user_id, user_name))
    return bot_answer


async def process_balls_command(msg: types.Message) -> BotAnswer:
    bot_answer = BotAnswer()
    user_name = get_user_first_name(msg)
    user_id = get_user_id(msg)
    bot_answer.set_reply(await asyncio.to_thread(__balls_service.handle, user_id, user_name))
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
