"""Единое место хранения наименований сущностей MongoDB.

Здесь собраны имена коллекций, полей и индексов, используемые репозиториями
и миграциями.
"""


class UsersNames:
    COLLECTION = "user_stats"
    USER_ID_FIELD = "user_id"
    STATS_FIELD = "user_stat"
    USER_ID_INDEX = "user_id_index"


class JokesNames:
    COLLECTION = "jokes"
    HASH_FIELD = "hash_id"
    TEXT_FIELD = "text"
    HASH_INDEX = "jokes_uniq_index"


class WordsNames:
    COLLECTION = "words_triggers"
    GROUP_FIELD = "grope"
    TRIGGERS_FIELD = "triggers"
    JOKE_TRIGGERS_GROUP = "joke_trigger_words"
    GREETINGS_GROUP = "greatings_trigger_words"
    FOUL_LANG_GROUP = "foul_lang_trigger_words"


class SettingsNames:
    COLLECTION = "bot_settings"
    SETTINGS_ID_FIELD = "settings_id"
    ERROR_CHAT_FIELD = "error_chat_id"
    SETTINGS_ID = "main"