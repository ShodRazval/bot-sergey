from datetime import datetime

from pymongo.collection import Collection
from pymongo.database import Database

from application.datasource.entity.user_data import User
from application.datasource.entity_names import UsersNames


class UserStatsRepository:
    __users_collection: Collection[User]

    def __init__(self, database: Database):
        self.__users_collection = database[UsersNames.COLLECTION]

    def fuck_off_inc(self, user_id):
        self.__users_collection.update_one({UsersNames.USER_ID_FIELD: user_id}, {"$inc": {UsersNames.STATS_FIELD: 1}}, upsert=True)

    def get_user(self, user_id) -> User | None:
        """Возвращает документ пользователя одним запросом (или None, если его нет)."""
        return self.__users_collection.find_one({UsersNames.USER_ID_FIELD: user_id})

    def get_dick_length(self, user_id) -> float:
        user = self.__users_collection.find_one({UsersNames.USER_ID_FIELD: user_id})
        if user is None or UsersNames.DICK_LENGTH_FIELD not in user:
            return 0.0
        return user[UsersNames.DICK_LENGTH_FIELD]

    def update_dick_length(self, user_id, value: float):
        self.__users_collection.update_one(
            {UsersNames.USER_ID_FIELD: user_id},
            {
                "$set": {
                    UsersNames.DICK_LENGTH_FIELD: value,
                    UsersNames.LAST_BIGGER_FIELD: datetime.now(),
                }
            },
            upsert=True,
        )

    def get_last_bigger_time(self, user_id) -> datetime | None:
        user = self.__users_collection.find_one({UsersNames.USER_ID_FIELD: user_id})
        if user is None or UsersNames.LAST_BIGGER_FIELD not in user:
            return None
        return user[UsersNames.LAST_BIGGER_FIELD]

    def get_ball_r(self, user_id) -> float:
        return self._get_ball(user_id, UsersNames.BALL_R_FIELD)

    def get_ball_l(self, user_id) -> float:
        return self._get_ball(user_id, UsersNames.BALL_L_FIELD)

    def _get_ball(self, user_id, field: str) -> float:
        user = self.__users_collection.find_one({UsersNames.USER_ID_FIELD: user_id})
        if user is None or field not in user:
            return 0.0
        return user[field]

    def update_balls(self, user_id, ball_r: float, ball_l: float):
        self.__users_collection.update_one(
            {UsersNames.USER_ID_FIELD: user_id},
            {
                "$set": {
                    UsersNames.BALL_R_FIELD: ball_r,
                    UsersNames.BALL_L_FIELD: ball_l,
                    UsersNames.LAST_BALLS_FIELD: datetime.now(),
                }
            },
            upsert=True,
        )

    def get_last_balls_time(self, user_id) -> datetime | None:
        user = self.__users_collection.find_one({UsersNames.USER_ID_FIELD: user_id})
        if user is None or UsersNames.LAST_BALLS_FIELD not in user:
            return None
        return user[UsersNames.LAST_BALLS_FIELD]


