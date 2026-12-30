import os

# Наименования сущностей (коллекций, полей) заданы в коде
# (application/datasource/entity_names.py), поэтому тесты от них не зависят.
# Оставляем только токен, который нужен bot_controller на этапе импорта.
TEST_ENV = {
    "API_TOKEN": "123456789:AAUnitTestToken",
}

for _key, _value in TEST_ENV.items():
    os.environ.setdefault(_key, _value)