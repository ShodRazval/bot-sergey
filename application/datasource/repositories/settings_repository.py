from pymongo.collection import Collection
from pymongo.database import Database

from application.datasource.entity.bot_settings import BotSettings, UserSettings
from application.datasource.entity_names import SettingsNames, UserSettingsNames


class SettingsRepository:
    __settings_collection: Collection[BotSettings]
    __user_settings_collection: Collection[UserSettings]

    def __init__(self, database: Database):
        self.__settings_collection = database[SettingsNames.COLLECTION]
        self.__user_settings_collection = database[UserSettingsNames.COLLECTION]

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

    def set_user_admin(self, user_id: str) -> None:
        self.__user_settings_collection.update_one(
            {UserSettingsNames.USER_ID_FIELD: user_id},
            {"$set": {
                UserSettingsNames.USER_ID_FIELD: user_id,
                UserSettingsNames.IS_ADMIN_FIELD: True,
            }},
            upsert=True
        )

    def is_user_admin(self, user_id: str) -> bool:
        settings = self.__user_settings_collection.find_one({UserSettingsNames.USER_ID_FIELD: user_id})
        if settings is None:
            return False
        return bool(settings.get(UserSettingsNames.IS_ADMIN_FIELD, False))