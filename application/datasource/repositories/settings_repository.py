from pymongo.collection import Collection
from pymongo.database import Database

from application.datasource.entity.bot_settings import BotSettings
from application.datasource.entity_names import SettingsNames


class SettingsRepository:
    __settings_collection: Collection[BotSettings]

    def __init__(self, database: Database):
        self.__settings_collection = database[SettingsNames.COLLECTION]

    def get_error_chat_id(self) -> int:
        settings = self.__settings_collection.find_one({SettingsNames.SETTINGS_ID_FIELD: SettingsNames.SETTINGS_ID})
        if settings is None:
            return 0
        return settings.get(SettingsNames.ERROR_CHAT_FIELD, 0)

    def set_error_chat_id(self, chat_id: int) -> None:
        self.__settings_collection.update_one(
            {SettingsNames.SETTINGS_ID_FIELD: SettingsNames.SETTINGS_ID},
            {"$set": {SettingsNames.ERROR_CHAT_FIELD: chat_id}},
            upsert=True
        )