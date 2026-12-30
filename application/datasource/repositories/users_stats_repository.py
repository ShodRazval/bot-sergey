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

    def find_user(self, user_id):
        user = self.__users_collection.find_one({UsersNames.USER_ID_FIELD: user_id})
        if user is None:
            return 0
        return user[UsersNames.STATS_FIELD]

    def get_dick_length(self, user_id) -> float:
        user = self.__users_collection.find_one({UsersNames.USER_ID_FIELD: user_id})
        if user is None or UsersNames.DICK_LENGTH_FIELD not in user:
            return 0.0
        return user[UsersNames.DICK_LENGTH_FIELD]

    def update_dick_length(self, user_id, value: float):
        self.__users_collection.update_one(
            {UsersNames.USER_ID_FIELD: user_id},
            {"$set": {UsersNames.DICK_LENGTH_FIELD: value}},
            upsert=True,
        )


