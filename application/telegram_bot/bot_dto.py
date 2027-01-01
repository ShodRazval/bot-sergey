from aiogram import Bot
from aiogram.types import Message


class BotAnswer:
    is_end: bool

    is_reply: bool
    is_joke: bool
    reply_text: str
    joke_text: str

    def __init__(self):
        self.is_reply = False
        self.is_joke = False
        self.is_end = False

    def set_reply(self, reply_text):
        self.is_reply = True
        self.reply_text = reply_text

    def set_joke(self, reply_text):
        self.is_joke = True
        self.joke_text = reply_text

    def end_flow(self):
        self.is_end = True

    def is_end_check(self) -> bool:
        return self.is_end


async def reply(msg: Message, answer: BotAnswer, bot: Bot):
    """Отправляет пользователю ответ из BotAnswer через заданного бота."""
    if answer.is_reply:
        await msg.answer(answer.reply_text)
    if answer.is_joke:
        await bot.send_message(chat_id=msg.chat.id, text=answer.joke_text)