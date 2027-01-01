import pytest

import application.telegram_bot.system_processor as sp
from application.flow.authorization_service import AuthorizationService


class _FakeMessage:
    def __init__(self, text=None, from_user=None, chat=None):
        self.text = text
        self.from_user = from_user
        self.chat = chat


class _FakeUser:
    def __init__(self, first_name="Тест", username=None, id=1, last_name=None):
        self.first_name = first_name
        self.username = username
        self.id = id
        self.last_name = last_name


class _FakeChat:
    def __init__(self, id=1, type="private"):
        self.id = id
        self.type = type


def _set_module_global(name, value):
    setattr(sp, name, value)


def _uid(user):
    """Ожидаемый хеш-идентификатор пользователя (та же схема, что и в проде)."""
    return sp.get_user_id(_FakeMessage(text=None, from_user=user, chat=_FakeChat()))


class _FakeSettingsRepository:
    def __init__(self):
        self.error_chat_id = 0
        self.admins = set()

    def get_error_chat_id(self):
        return self.error_chat_id

    def set_error_chat_id(self, chat_id):
        self.error_chat_id = chat_id

    def set_user_admin(self, user_id):
        self.admins.add(user_id)

    def is_user_admin(self, user_id):
        return user_id in self.admins


def _make_auth(settings=None, token="unit-test-token", admin_user_id=None):
    settings = settings or _FakeSettingsRepository()
    if admin_user_id is not None:
        settings.set_user_admin(admin_user_id)
    return AuthorizationService(settings, token)


@pytest.fixture(autouse=True)
def _reset_globals():
    _set_module_global("__settings_repository", None)
    _set_module_global("__database_stats_repository", None)
    _set_module_global("__authorization_service", None)
    _set_module_global("__public_handler_chain", None)
    yield


class TestSetErrorChatCommand:
    @pytest.mark.asyncio
    async def test_sets_current_chat_and_confirms(self, _reset_globals):
        fake_settings = _FakeSettingsRepository()
        _set_module_global("__settings_repository", fake_settings)
        _set_module_global("__authorization_service", _make_auth(fake_settings))

        msg = _FakeMessage(text="/set_error_chat unit-test-token", from_user=_FakeUser(), chat=_FakeChat(id=777))

        answer = await sp.process_set_error_chat_command(msg)

        assert fake_settings.error_chat_id == 777
        assert answer.is_reply is True
        assert "777" in answer.reply_text

    @pytest.mark.asyncio
    async def test_get_error_chat_id_returns_configured_chat(self, _reset_globals):
        fake_settings = _FakeSettingsRepository()
        fake_settings.error_chat_id = 42
        _set_module_global("__settings_repository", fake_settings)

        assert sp.get_error_chat_id() == 42

    @pytest.mark.asyncio
    async def test_get_error_chat_id_zero_when_none_configured(self, _reset_globals):
        _set_module_global("__settings_repository", _FakeSettingsRepository())

        assert sp.get_error_chat_id() == 0


class TestDbStatsCommand:
    @pytest.mark.asyncio
    async def test_lists_total_and_collection_sizes(self, _reset_globals):
        stats = sp.DatabaseStats(
            total_size=2048,
            total_storage_size=1024,
            collections=[
                sp.CollectionStats(name="jokes", size=1500, storage_size=750, count=10),
                sp.CollectionStats(name="user_stats", size=548, storage_size=274, count=3),
            ],
        )

        class _FakeDbStatsRepository:
            def get_database_stats(self):
                return stats

        _set_module_global("__database_stats_repository", _FakeDbStatsRepository())
        msg = _FakeMessage(text="/db_stats", from_user=_FakeUser(), chat=_FakeChat())

        answer = await sp.process_db_stats_command(msg)

        assert answer.is_reply is True
        assert "Всего: 2.0 КБ" in answer.reply_text
        assert "jokes — 1.5 КБ (10 док.)" in answer.reply_text
        assert "user_stats — 548.0 Б (3 док.)" in answer.reply_text
        # Коллекции выводятся в алфавитном порядке.
        assert answer.reply_text.index("jokes") < answer.reply_text.index("user_stats")


class TestAddAdminCommand:
    @pytest.mark.asyncio
    async def test_grants_admin_with_correct_token(self, _reset_globals):
        settings = _FakeSettingsRepository()
        _set_module_global("__authorization_service", _make_auth(settings, token="unit-test-token"))

        user = _FakeUser(id=123)
        msg = _FakeMessage(text="/add_admin unit-test-token", from_user=user, chat=_FakeChat())

        answer = await sp.process_add_admin_command(msg)

        assert answer.is_reply is True
        assert answer.reply_text == "Вы добавлены в администраторы"
        assert settings.is_user_admin(_uid(user)) is True

    @pytest.mark.asyncio
    async def test_rejects_wrong_token(self, _reset_globals):
        settings = _FakeSettingsRepository()
        _set_module_global("__authorization_service", _make_auth(settings, token="unit-test-token"))

        user = _FakeUser(id=123)
        msg = _FakeMessage(text="/add_admin wrong-token", from_user=user, chat=_FakeChat())

        answer = await sp.process_add_admin_command(msg)

        assert answer.is_reply is True
        assert answer.reply_text == "Неверный токен"
        assert settings.is_user_admin(_uid(user)) is False

    @pytest.mark.asyncio
    async def test_usage_without_token(self, _reset_globals):
        settings = _FakeSettingsRepository()
        _set_module_global("__authorization_service", _make_auth(settings, token="unit-test-token"))

        user = _FakeUser(id=123)
        msg = _FakeMessage(text="/add_admin", from_user=user, chat=_FakeChat())

        answer = await sp.process_add_admin_command(msg)

        assert answer.is_reply is True
        assert "Использование" in answer.reply_text
        assert settings.is_user_admin(_uid(user)) is False


class TestFormatBytes:
    def test_units(self):
        assert sp.format_bytes(0) == "0.0 Б"
        assert sp.format_bytes(512) == "512.0 Б"
        assert sp.format_bytes(2048) == "2.0 КБ"
        assert sp.format_bytes(5 * 1024 * 1024) == "5.0 МБ"
        assert sp.format_bytes(2 * 1024 ** 3) == "2.0 ГБ"