import os

# Репозитории читают имена коллекций и полей из окружения на уровне импорта модуля.
# Задаём их на этапе импорта conftest (раньше, чем будут импортированы тестовые модули),
# чтобы тесты не зависели от .env и имя коллекции не оказалось None.
TEST_ENV = {
    "MONGO_USERS_COLLECTION_NAME": "users",
    "MONGO_JOKES_COLLECTION_NAME": "jokes",
    "MONGO_JOKE_TRIGGERS_COLLECTION_NAME": "words",
    "MONGO_SETTINGS_COLLECTION_NAME": "settings",
    "SETTINGS_ID_FIELD_NAME": "settings_id",
    "SETTINGS_ERROR_CHAT_FIELD_NAME": "error_chat_id",
    "SETTINGS_ID_DEFAULT": "main",
    "USER_ID_FIELD_NAME": "user_id",
    "USER_STATS_FIELD_NAME": "stats",
    "USER_INDEX_NAME": "user_id_index",
    "JOKES_HASH_FIELD_NAME": "hash",
    "JOKES_TEXT_FIELD_NAME": "text",
    "JOKES_HASH_INDEX_NAME": "hash_index",
    "GROUP_FIELD_NAME": "group",
    "TRIGGERS_FIELD_NAME": "triggers",
    "JOKE_TRIGGER_GROPE": "joke_triggers",
    "GREETINGS_TRIGGER_GROPE": "greet_triggers",
    "FOUL_LANG_TRIGGER_GROPE": "foul_triggers",
    # Валидный токен только для того, чтобы bot_controller мог импортироваться
    # (на импорте создаётся Bot(token=...)); сетевых вызовов нет.
    "API_TOKEN": "123456789:AAUnitTestToken",
}

for _key, _value in TEST_ENV.items():
    os.environ.setdefault(_key, _value)