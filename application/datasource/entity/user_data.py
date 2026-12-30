from datetime import datetime
from typing import TypedDict


class User(TypedDict):
    user_id: str
    user_stat: int
    dick_length: float
    last_bigger_time: datetime
    ball_r: float
    ball_l: float
    last_balls_time: datetime