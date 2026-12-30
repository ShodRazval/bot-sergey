from typing import TypedDict


class BotSettings(TypedDict):
    error_chat_id: int


class UserSettings(TypedDict):
    user_id: str
    is_admin: bool