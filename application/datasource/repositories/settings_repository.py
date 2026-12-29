import os

from pymongo.collection import Collection
from pymongo.database import Database

from application.datasource.entity.bot_settings import BotSettings


class SettingsRepository:
    __settings_collection_name = os.environ.get('MONGO_SETTINGS_COLLECTION_NAME')
    __settings_id_field = os.environ.get('SETTINGS_ID_FIELD_NAME')
    __error_chat_field = os.environ.get('SETTINGS_ERROR_CHAT_FIELD_NAME')
    __settings_id = os.environ.get('SETTINGS_ID_DEFAULT')

    __settings_collection: Collection[BotSettings]

    def __init__(self, database: Database):
        self.__settings_collection = database[self.__settings_collection_name]

    def get_error_chat_id(self) -> int:
        settings = self.__settings_collection.find_one({self.__settings_id_field: self.__settings_id})
        if settings is None:
            return 0
        return settings.get(self.__error_chat_field, 0)

    def set_error_chat_id(self, chat_id: int) -> None:
        self.__settings_collection.update_one(
            {self.__settings_id_field: self.__settings_id},
            {"$set": {self.__error_chat_field: chat_id}},
            upsert=True
        )