import asyncio

from aiogram import types, Bot
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from application.games.konkurs_service import KonkursService
from application.telegram_bot.bot_dto import BotAnswer
from application.telegram_bot.message_utils import get_user_first_name_from_user, get_user_id_from_user

__konkurs_service: KonkursService

# Тексты сообщений.
HEADER = "🎲 Розыгрыш «Долбаёб дня»!"
NO_PARTICIPANTS = "Пока никто не записался."
PARTICIPANTS_LABEL = "Участники:"
RESULT_TEMPLATE = "🏆 Долбаёб дня: {name}!"
DRAW_WITHOUT_PARTICIPANTS = "Никто не участвовал — разыграть нечего."
NOT_FOUND = "Розыгрыш не найден (бот мог перезапуститься)."
FINISHED_ANSWER = "Конкурс завершён"
ALREADY_REGISTERED = "Вы уже участвуете в розыгрыше"

# Кнопки.
JOIN_LABEL = "Участвовать"
DRAW_LABEL = "Разыграть"

CALLBACK_PREFIX = "konkurs"
CALLBACK_JOIN = "join"
CALLBACK_DRAW = "draw"

# Авто-завершение: при старте планируем задачу, которая через CONTEST_SECONDS
# сама разыгрывает победителя и убирает кнопки.
__auto_close_tasks: dict[int, asyncio.Task] = {}


def init_konkurs_processor(konkurs_service: KonkursService):
    global __konkurs_service
    __konkurs_service = konkurs_service


def _callback_data(action: str, raffle_id: int) -> str:
    return f"{CALLBACK_PREFIX}:{action}:{raffle_id}"


def _build_markup(raffle_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(text=JOIN_LABEL, callback_data=_callback_data(CALLBACK_JOIN, raffle_id)),
            InlineKeyboardButton(text=DRAW_LABEL, callback_data=_callback_data(CALLBACK_DRAW, raffle_id)),
        ]]
    )


def _format_participants(names: list[str]) -> str:
    if not names:
        return NO_PARTICIPANTS
    lines = [f"{i + 1}. {name}" for i, name in enumerate(names)]
    return PARTICIPANTS_LABEL + "\n" + "\n".join(lines)


def _format_winner(winner: dict) -> str:
    """Имя победителя с тегом @username, если он задан."""
    name = winner["name"]
    username = winner.get("username")
    if username:
        return f"{name} (@{username})"
    return name


def _raffle_id_from_callback(data: str) -> int | None:
    try:
        return int(data.rsplit(":", 1)[-1])
    except (ValueError, IndexError):
        return None


def _schedule_auto_close(raffle_id: int, chat_id: int, message_id: int, bot: Bot) -> None:
    task = asyncio.get_running_loop().create_task(
        _auto_close(raffle_id, chat_id, message_id, bot)
    )
    __auto_close_tasks[raffle_id] = task


def _cancel_auto_close(raffle_id: int) -> None:
    task = __auto_close_tasks.pop(raffle_id, None)
    if task and not task.done():
        task.cancel()


async def process_konkurs_command(msg: types.Message, bot: Bot) -> BotAnswer:
    """Отправляет сообщение с кнопками «Участвовать»/«Разыграть» и планирует авто-завершение."""
    raffle_id = msg.message_id
    __konkurs_service.start(raffle_id)
    sent = await bot.send_message(
        chat_id=msg.chat.id,
        text=f"{HEADER}\n{_format_participants([])}",
        reply_markup=_build_markup(raffle_id),
    )
    _schedule_auto_close(raffle_id, sent.chat.id, sent.message_id, bot)
    return BotAnswer()


async def process_konkurs_join(callback: CallbackQuery, bot: Bot) -> None:
    """Добавляет нажавшего в участники и обновляет список в сообщении."""
    raffle_id = _raffle_id_from_callback(callback.data)
    if raffle_id is None:
        await callback.answer(NOT_FOUND)
        return

    if __konkurs_service.is_finished(raffle_id) or __konkurs_service.is_expired(raffle_id):
        await callback.answer(FINISHED_ANSWER)
        return

    user = callback.from_user
    user_id = get_user_id_from_user(user)
    name = get_user_first_name_from_user(user) or str(getattr(user, "id", ""))
    username = getattr(user, "username", None)
    added, names = __konkurs_service.join(raffle_id, user_id, name, username)
    if names is None:
        await callback.answer(NOT_FOUND)
        return

    # Повторное нажатие того же участника не меняет список — не редактируем
    # сообщение, иначе Telegram вернёт «message is not modified».
    if not added:
        await callback.answer(ALREADY_REGISTERED)
        return

    await callback.message.edit_text(
        f"{HEADER}\n{_format_participants(names)}",
        reply_markup=_build_markup(raffle_id),
    )
    await callback.answer()


async def process_konkurs_draw(callback: CallbackQuery, bot: Bot) -> None:
    """Разыгрывает случайного участника и завершает голосование (убирает кнопки)."""
    raffle_id = _raffle_id_from_callback(callback.data)
    if raffle_id is None:
        await callback.answer(NOT_FOUND)
        return

    winner = __konkurs_service.draw(raffle_id)
    _cancel_auto_close(raffle_id)
    if winner is None:
        await callback.message.edit_text(f"{HEADER}\n{DRAW_WITHOUT_PARTICIPANTS}")
        await callback.answer()
        return

    await callback.message.edit_text(RESULT_TEMPLATE.format(name=_format_winner(winner)), reply_markup=None)
    await callback.answer()


async def _auto_close(raffle_id: int, chat_id: int, message_id: int, bot: Bot) -> None:
    """Автоматическое завершение по истечении времени записи."""
    remaining = __konkurs_service.remaining_seconds(raffle_id)
    if remaining > 0:
        await asyncio.sleep(remaining)

    __auto_close_tasks.pop(raffle_id, None)
    if __konkurs_service.is_finished(raffle_id):
        return

    winner = __konkurs_service.draw(raffle_id)
    text = RESULT_TEMPLATE.format(name=_format_winner(winner)) if winner else f"{HEADER}\n{DRAW_WITHOUT_PARTICIPANTS}"
    await bot.edit_message_text(chat_id=chat_id, message_id=message_id, text=text)