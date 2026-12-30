from datetime import datetime
from typing import TypedDict


class User(TypedDict):
    user_id: str
    stats: int
    dick_length: float
    last_bigger_time: datetime