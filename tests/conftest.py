import os

# Наименования сущностей (коллекций, полей) заданы в коде
# (application/datasource/entity_names.py), поэтому тесты от них не зависят.
# Оставляем только токены, которые нужны bot_controller / bot_processor на этапе импорта.
TEST_ENV = {
    "API_TOKEN": "123456789:AAUnitTestToken",
    "UPDATE_JOKES_TOKEN": "unit-test-token",
}

for _key, _value in TEST_ENV.items():
    os.environ.setdefault(_key, _value)