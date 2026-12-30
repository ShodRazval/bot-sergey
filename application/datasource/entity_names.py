"""Единое место хранения наименований сущностей MongoDB.

Здесь собраны имена коллекций, полей и индексов, используемые репозиториями
и миграциями.
"""


class UsersNames:
    COLLECTION: str = "user_stats"
    USER_ID_FIELD: str = "user_id"
    STATS_FIELD: str = "user_stat"
    DICK_LENGTH_FIELD: str = "dick_length"
    LAST_BIGGER_FIELD: str = "last_bigger_time"
    BALL_R_FIELD: str = "ball_r"
    BALL_L_FIELD: str = "ball_l"
    LAST_BALLS_FIELD: str = "last_balls_time"
    USER_ID_INDEX: str = "user_id_index"


class JokesNames:
    COLLECTION: str = "jokes"
    HASH_FIELD: str = "hash_id"
    TEXT_FIELD: str = "text"
    HASH_INDEX: str = "jokes_uniq_index"


class WordsNames:
    COLLECTION: str = "words_triggers"
    GROUP_FIELD: str = "grope"
    TRIGGERS_FIELD: str = "triggers"
    JOKE_TRIGGERS_GROUP: str = "joke_trigger_words"
    GREETINGS_GROUP: str = "greatings_trigger_words"
    FOUL_LANG_GROUP: str = "foul_lang_trigger_words"


class SettingsNames:
    COLLECTION: str = "bot_settings"
    SETTINGS_ID_FIELD: str = "settings_id"
    ERROR_CHAT_FIELD: str = "error_chat_id"
    SETTINGS_ID: str = "main"


class UserSettingsNames:
    COLLECTION: str = "user_settings"
    USER_ID_FIELD: str = "user_id"
    IS_ADMIN_FIELD: str = "is_admin"
    USER_ID_INDEX: str = "user_settings_user_id_index"