"""Единое место хранения наименований сущностей MongoDB.

Здесь собраны имена коллекций, полей и индексов, используемые репозиториями
и миграциями. Значения зафиксированы в коде и не берутся из .env.
"""


class UsersNames:
    COLLECTION = "users"
    USER_ID_FIELD = "user_id"
    STATS_FIELD = "stats"
    USER_ID_INDEX = "user_id_index"


class JokesNames:
    COLLECTION = "jokes"
    HASH_FIELD = "hash"
    TEXT_FIELD = "text"
    HASH_INDEX = "hash_index"


class WordsNames:
    COLLECTION = "words"
    GROUP_FIELD = "group"
    TRIGGERS_FIELD = "triggers"
    JOKE_TRIGGERS_GROUP = "joke_triggers"
    GREETINGS_GROUP = "greet_triggers"
    FOUL_LANG_GROUP = "foul_triggers"


class SettingsNames:
    COLLECTION = "settings"
    SETTINGS_ID_FIELD = "settings_id"
    ERROR_CHAT_FIELD = "error_chat_id"
    SETTINGS_ID = "main"