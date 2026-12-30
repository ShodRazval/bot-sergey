import asyncio
import threading

import pytest

import application.telegram_bot.bot_processor as bp
import application.telegram_bot.jokes_processor as jp
from application.flow.authorization_service import AuthorizationService
from application.flow.handlers.foul_lang_handler import FoulLangHandler
from application.flow.handlers.greet_handler import GreetHandler
from application.flow.handlers.joke_handler import JokeHandler
from application.flow.jokes_processing_service import JokesProcessingService
from application.telegram_bot.authorization_middleware import AuthorizationMiddleware, _extract_command
from application.telegram_bot.bot_dto import BotAnswer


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
    setattr(bp, name, value)


def _uid(user):
    """Ожидаемый хеш-идентификатор пользователя (та же схема, что и в проде)."""
    return bp.get_user_id(_FakeMessage(text=None, from_user=user, chat=_FakeChat()))


def _make_auth(settings=None, token="unit-test-token", admin_user_id=None):
    settings = settings or _FakeSettingsRepository()
    if admin_user_id is not None:
        settings.set_user_admin(admin_user_id)
    return AuthorizationService(settings, token)


def _install_private_chain(foul=None, greet=None, joke=None, users_repo=None, jokes_repo=None):
    """Собирает цепочку обработчиков приватного чата и ставит её в модуль bp."""
    chain = bp.HandlerChain([
        FoulLangHandler(users_repo, foul or []),
        GreetHandler(greet or []),
        JokeHandler(jokes_repo, joke or []),
    ])
    _set_module_global("__private_handler_chain", chain)


@pytest.fixture(autouse=True)
def _reset_globals():
    # Глобалы модуля с именем __xxx: в классе Python манглирует ссылку
    # bp.__users_repository -> bp._ClassName__users_repository, поэтому задаём
    # их через setattr, чтобы достучаться до настоящего атрибута модуля.
    _set_module_global("__users_repository", None)
    _set_module_global("__joke_repository", None)
    _set_module_global("__settings_repository", None)
    _set_module_global("__authorization_service", None)
    _set_module_global("__public_handler_chain", None)
    _set_module_global("__private_handler_chain", None)
    _set_module_global("__bigger_service", None)
    _set_module_global("__balls_service", None)
    yield


@pytest.fixture
def _reset_jokes_processor():
    _set_module_global("__jokes_processing_service", None)
    setattr(jp, "__new_jokes_group_buffer", {})
    setattr(jp, "__new_jokes_group_tasks", {})
    yield


class TestPrivateChatNoText:
    @pytest.mark.asyncio
    async def test_no_text_returns_empty_answer_without_crash(self, _reset_globals):
        msg = _FakeMessage(
            text=None,
            from_user=_FakeUser(),
            chat=_FakeChat(),
        )

        answer = await bp.process_private_chat_message(msg)

        assert isinstance(answer, BotAnswer)
        assert answer.is_reply is False
        assert answer.is_joke is False


class TestPrivateChatWithText:
    @pytest.mark.asyncio
    async def test_foul_trigger_sets_reply(self, _reset_globals):
        users_repo = _FakeUsersRepository()
        jokes_repo = _FakeJokesRepository()
        _install_private_chain(foul=["пидор"], users_repo=users_repo, jokes_repo=jokes_repo)

        msg = _FakeMessage(
            text="Ты пидор",
            from_user=_FakeUser(),
            chat=_FakeChat(),
        )

        answer = await bp.process_private_chat_message(msg)

        assert answer.is_reply is True
        assert "Пошел нахуй" in answer.reply_text

    @pytest.mark.asyncio
    async def test_greet_trigger_sets_reply(self, _reset_globals):
        _install_private_chain(greet=["прив"])

        msg = _FakeMessage(text="Привет, как дела", from_user=_FakeUser(), chat=_FakeChat())

        answer = await bp.process_private_chat_message(msg)

        assert answer.is_reply is True
        assert "Здарова" in answer.reply_text

    @pytest.mark.asyncio
    async def test_joke_trigger_sets_joke(self, _reset_globals):
        _install_private_chain(joke=["анек"], jokes_repo=_FakeJokesRepository())

        msg = _FakeMessage(text="Расскажи анек", from_user=_FakeUser(), chat=_FakeChat())

        answer = await bp.process_private_chat_message(msg)

        assert answer.is_joke is True
        assert answer.joke_text == "Анекдот"

    @pytest.mark.asyncio
    async def test_foul_short_circuits_greet_and_joke(self, _reset_globals):
        """Мат завершает обработку — приветствие и анекдот не срабатывают."""
        users_repo = _FakeUsersRepository()
        _install_private_chain(
            foul=["пидор"],
            greet=["прив"],
            joke=["анек"],
            users_repo=users_repo,
            jokes_repo=_FakeJokesRepository(),
        )

        msg = _FakeMessage(text="Ты пидор, прив, анек", from_user=_FakeUser(), chat=_FakeChat())

        answer = await bp.process_private_chat_message(msg)

        assert answer.is_reply is True
        assert "Пошел нахуй" in answer.reply_text
        assert answer.is_joke is False


class _FakeUsersRepository:
    def __init__(self, dick_length=0.0, ball_r=0.0, ball_l=0.0):
        self.dick_length = dick_length
        self.last_bigger_time = None
        self.ball_r = ball_r
        self.ball_l = ball_l

    def fuck_off_inc(self, user_id):
        pass

    def find_user(self, user_id):
        return 1

    def get_dick_length(self, user_id):
        return self.dick_length

    def get_last_bigger_time(self, user_id):
        return self.last_bigger_time

    def get_ball_r(self, user_id):
        return self.ball_r

    def get_ball_l(self, user_id):
        return self.ball_l

    def update_dick_length(self, user_id, value):
        self.dick_length = value
        self.last_bigger_time = bp.datetime.now()


class _FakeJokesRepository:
    def get_random_joke(self):
        return "Анекдот"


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


class TestSetErrorChatCommand:
    @pytest.mark.asyncio
    async def test_sets_current_chat_and_confirms(self, _reset_globals):
        fake_settings = _FakeSettingsRepository()
        _set_module_global("__settings_repository", fake_settings)
        _set_module_global("__authorization_service", _make_auth(fake_settings))

        msg = _FakeMessage(text="/set_error_chat unit-test-token", from_user=_FakeUser(), chat=_FakeChat(id=777))

        answer = await bp.process_set_error_chat_command(msg)

        assert fake_settings.error_chat_id == 777
        assert answer.is_reply is True
        assert "777" in answer.reply_text

    @pytest.mark.asyncio
    async def test_get_error_chat_id_returns_configured_chat(self, _reset_globals):
        fake_settings = _FakeSettingsRepository()
        fake_settings.error_chat_id = 42
        _set_module_global("__settings_repository", fake_settings)

        assert bp.get_error_chat_id() == 42

    @pytest.mark.asyncio
    async def test_get_error_chat_id_zero_when_none_configured(self, _reset_globals):
        _set_module_global("__settings_repository", _FakeSettingsRepository())

        assert bp.get_error_chat_id() == 0


class TestBlockingWorkOffloaded:
    """Блокирующие вызовы (pymongo, флоу) должны выполняться в рабочих потоках,
    не блокируя event loop: пока такой вызов «завис», другие корутины должны работать."""

    @pytest.mark.asyncio
    async def test_stats_command_blocking_repo_does_not_block_event_loop(self, _reset_globals):
        loop = asyncio.get_running_loop()
        entered = asyncio.Event()
        release = threading.Event()

        class _BlockingUsersRepository:
            def find_user(self, user_id):
                loop.call_soon_threadsafe(entered.set)
                assert release.wait(timeout=5)
                return 3

            def get_dick_length(self, user_id):
                return 0.0

            def get_ball_r(self, user_id):
                return 0.0

            def get_ball_l(self, user_id):
                return 0.0

        _set_module_global("__users_repository", _BlockingUsersRepository())
        msg = _FakeMessage(text="/stats", from_user=_FakeUser(first_name="Тест"), chat=_FakeChat())

        handler_task = asyncio.create_task(bp.process_stats_command(msg))

        # Дожидаемся, пока блокирующий repo-вызов ушёл в рабочий поток.
        await asyncio.wait_for(entered.wait(), timeout=5)

        # Пока рабочий поток заблокирован, loop свободен — другая корутина выполняется.
        probe_done = asyncio.Event()

        async def probe():
            probe_done.set()

        await probe()
        assert probe_done.is_set()

        release.set()
        answer = await handler_task
        assert answer.is_reply is True
        assert "3" in answer.reply_text

    @pytest.mark.asyncio
    async def test_public_chat_flow_runs_in_worker_thread(self, _reset_globals):
        loop = asyncio.get_running_loop()
        entered = asyncio.Event()
        release = threading.Event()

        class _BlockingChain:
            def handle(self, msg, answer):
                loop.call_soon_threadsafe(entered.set)
                assert release.wait(timeout=5)
                answer.set_reply("ответ")
                return answer

        _set_module_global("__public_handler_chain", _BlockingChain())
        msg = _FakeMessage(text="привет серёж", from_user=_FakeUser(), chat=_FakeChat(type="group"))

        handler_task = asyncio.create_task(bp.process_public_chat_message(msg))

        await asyncio.wait_for(entered.wait(), timeout=5)

        probe_done = asyncio.Event()

        async def probe():
            probe_done.set()

        await probe()
        assert probe_done.is_set()

        release.set()
        answer = await handler_task
        assert answer.is_reply is True


class _FakeDocument:
    def __init__(self, file_id, file_name):
        self.file_id = file_id
        self.file_name = file_name


class _FakeMessageWithDoc:
    def __init__(self, text, document, media_group_id=None, chat=None, from_user=None):
        self.text = text
        self.document = document
        self.media_group_id = media_group_id
        self.chat = chat or _FakeChat()
        self.from_user = from_user or _FakeUser(id=1)
        self.caption = None

    @property
    def html_text(self):
        return self.text


class _FakeBot:
    JOKE_HTML = ('<html><body>'
                 '<div class="text">Длинный анекдот про программиста номер один</div>'
                 '<div class="text">Длинный анекдот про программиста номер два</div>'
                 '</body></html>')

    def __init__(self):
        self.downloaded = []
        self.sent = []

    async def download(self, file):
        self.downloaded.append(file)
        return self.JOKE_HTML

    async def send_message(self, chat_id, text):
        self.sent.append((chat_id, text))


class _FakeJokesInsertRepository:
    def __init__(self):
        self.inserted = []

    def insert_jokes_dataset(self, jokes):
        self.inserted.extend(jokes)
        return 0


class _FakeJokesProcessingService:
    def __init__(self):
        self.processed_files = []

    def process_files(self, files):
        self.processed_files.extend(files)
        answer = BotAnswer()
        answer.set_reply(f"обработано файлов: {len(files)}")
        return answer


class TestNewJokesProcessing:
    @pytest.mark.asyncio
    async def test_single_document_with_token_is_processed(self, _reset_globals, _reset_jokes_processor):
        service = _FakeJokesProcessingService()
        setattr(jp, "__jokes_processing_service", service)
        _set_module_global("__authorization_service", _make_auth(admin_user_id=_uid(_FakeUser(id=1))))
        bot = _FakeBot()
        msg = _FakeMessageWithDoc(
            text="/add_new_jokes unit-test-token",
            document=_FakeDocument(file_id="file_1", file_name="jokes.html"),
        )

        answer = await jp.process_new_jokes(msg, bot)

        assert answer.is_reply is True
        assert answer.reply_text == "обработано файлов: 1"
        assert bot.downloaded == ["file_1"]
        assert service.processed_files == [_FakeBot.JOKE_HTML]

    @pytest.mark.asyncio
    async def test_single_document_without_token_is_rejected(self, _reset_globals, _reset_jokes_processor):
        service = _FakeJokesProcessingService()
        setattr(jp, "__jokes_processing_service", service)
        _set_module_global("__authorization_service", _make_auth())
        bot = _FakeBot()
        msg = _FakeMessageWithDoc(
            text="без токена",
            document=_FakeDocument(file_id="file_1", file_name="jokes.html"),
        )

        answer = await jp.process_new_jokes(msg, bot)

        assert answer.is_reply is True
        assert answer.reply_text == "Твой батя пидор, сынок"
        assert bot.downloaded == []
        assert service.processed_files == []

    @pytest.mark.asyncio
    async def test_media_group_documents_processed_together(self, _reset_globals, _reset_jokes_processor):
        jp.MEDIA_GROUP_FLUSH_DELAY_SEC = 0.05
        service = _FakeJokesProcessingService()
        setattr(jp, "__jokes_processing_service", service)
        _set_module_global("__authorization_service", _make_auth(admin_user_id=_uid(_FakeUser(id=1))))
        bot = _FakeBot()

        first = _FakeMessageWithDoc(
            text="/add_new_jokes unit-test-token",
            document=_FakeDocument(file_id="file_1", file_name="jokes.html"),
            media_group_id="group_1",
            chat=_FakeChat(id=777),
        )
        second = _FakeMessageWithDoc(
            text=None,
            document=_FakeDocument(file_id="file_2", file_name="more.html"),
            media_group_id="group_1",
            chat=_FakeChat(id=777),
        )

        # Первое сообщение стартует сбор группы, второе — добавляет документ.
        answer_first = await jp.process_new_jokes(first, bot)
        answer_second = await jp.process_new_jokes(second, bot)

        assert answer_first.is_reply is False
        assert answer_second.is_reply is False

        # Ждём завершения фоновой задачи обработки альбома.
        flush_task = jp.__dict__["__new_jokes_group_tasks"].get("group_1")
        assert flush_task is not None
        await asyncio.gather(flush_task)

        # Оба документа скачаны и отданы в сервис одной пачкой, в чат ушёл один ответ.
        assert bot.downloaded == ["file_1", "file_2"]
        assert service.processed_files == [_FakeBot.JOKE_HTML, _FakeBot.JOKE_HTML]
        assert bot.sent == [(777, "обработано файлов: 2")]

    @pytest.mark.asyncio
    async def test_media_group_rejected_when_no_token(self, _reset_globals, _reset_jokes_processor):
        jp.MEDIA_GROUP_FLUSH_DELAY_SEC = 0.05
        service = _FakeJokesProcessingService()
        setattr(jp, "__jokes_processing_service", service)
        _set_module_global("__authorization_service", _make_auth())
        bot = _FakeBot()
        chat = _FakeChat(id=777)

        first = _FakeMessageWithDoc(
            text="без токена",
            document=_FakeDocument(file_id="file_1", file_name="jokes.html"),
            media_group_id="group_1",
            chat=chat,
        )
        second = _FakeMessageWithDoc(
            text=None,
            document=_FakeDocument(file_id="file_2", file_name="more.html"),
            media_group_id="group_1",
            chat=chat,
        )

        answer_first = await jp.process_new_jokes(first, bot)
        answer_second = await jp.process_new_jokes(second, bot)

        # Отказ отправляется только из первого сообщения, второе глотается —
        # документы неавторизованной группы не обрабатываются.
        assert answer_first.is_reply is True
        assert answer_first.reply_text == "Твой батя пидор, сынок"
        assert answer_second.is_reply is False
        assert bot.downloaded == []
        assert service.processed_files == []

        # Фоновая задача просто чистит буфер, ничего не отправляя.
        flush_task = jp.__dict__["__new_jokes_group_tasks"].get("group_1")
        assert flush_task is not None
        await asyncio.gather(flush_task)
        assert bot.sent == []


class TestJokesProcessingService:
    def test_process_files_parses_and_inserts(self):
        repo = _FakeJokesInsertRepository()
        service = JokesProcessingService(repo)

        answer = service.process_files([_FakeBot.JOKE_HTML, _FakeBot.JOKE_HTML])

        assert answer.is_reply is True
        assert answer.reply_text == "Не получилось добавить 0 из 4"
        assert repo.inserted == [
            "Длинный анекдот про программиста номер один",
            "Длинный анекдот про программиста номер два",
            "Длинный анекдот про программиста номер один",
            "Длинный анекдот про программиста номер два",
        ]


class TestBiggerCommand:
    @pytest.mark.asyncio
    async def test_delegates_to_service_handle(self, _reset_globals):
        class _FakeBiggerService:
            def handle(self, user_id, user_name):
                return f"{user_name}: handled"

        _set_module_global("__bigger_service", _FakeBiggerService())
        msg = _FakeMessage(text="/bigger", from_user=_FakeUser(first_name="Тест"), chat=_FakeChat())

        answer = await bp.process_bigger_command(msg)

        assert answer.is_reply is True
        assert answer.reply_text == "Тест: handled"


class TestBallsCommand:
    @pytest.mark.asyncio
    async def test_delegates_to_service_handle(self, _reset_globals):
        class _FakeBallsService:
            def handle(self, user_id, user_name):
                return f"{user_name}: balls handled"

        _set_module_global("__balls_service", _FakeBallsService())
        msg = _FakeMessage(text="/balls", from_user=_FakeUser(first_name="Тест"), chat=_FakeChat())

        answer = await bp.process_balls_command(msg)

        assert answer.is_reply is True
        assert answer.reply_text == "Тест: balls handled"


class TestStatsCommand:
    @pytest.mark.asyncio
    async def test_includes_current_values(self, _reset_globals):
        repo = _FakeUsersRepository(dick_length=12.5, ball_r=8.0, ball_l=11.0)
        _set_module_global("__users_repository", repo)
        msg = _FakeMessage(text="/stats", from_user=_FakeUser(first_name="Тест"), chat=_FakeChat())

        answer = await bp.process_stats_command(msg)

        assert answer.is_reply is True
        assert "сходило нахуй 1 раз!" in answer.reply_text
        assert "Текущий размер: 12.5 см" in answer.reply_text
        assert "левое 11.0 см | правое 8.0 см" in answer.reply_text

    @pytest.mark.asyncio
    async def test_zero_ball_shows_absent(self, _reset_globals):
        repo = _FakeUsersRepository(dick_length=12.5, ball_r=0.0, ball_l=0.0)
        _set_module_global("__users_repository", repo)
        msg = _FakeMessage(text="/stats", from_user=_FakeUser(first_name="Тест"), chat=_FakeChat())

        answer = await bp.process_stats_command(msg)

        assert "левое отсутствует | правое отсутствует" in answer.reply_text


class TestAddAdminCommand:
    @pytest.mark.asyncio
    async def test_grants_admin_with_correct_token(self, _reset_globals):
        settings = _FakeSettingsRepository()
        _set_module_global("__authorization_service", _make_auth(settings, token="unit-test-token"))

        user = _FakeUser(id=123)
        msg = _FakeMessage(text="/add_admin unit-test-token", from_user=user, chat=_FakeChat())

        answer = await bp.process_add_admin_command(msg)

        assert answer.is_reply is True
        assert answer.reply_text == "Вы добавлены в администраторы"
        assert settings.is_user_admin(_uid(user)) is True

    @pytest.mark.asyncio
    async def test_rejects_wrong_token(self, _reset_globals):
        settings = _FakeSettingsRepository()
        _set_module_global("__authorization_service", _make_auth(settings, token="unit-test-token"))

        user = _FakeUser(id=123)
        msg = _FakeMessage(text="/add_admin wrong-token", from_user=user, chat=_FakeChat())

        answer = await bp.process_add_admin_command(msg)

        assert answer.is_reply is True
        assert answer.reply_text == "Неверный токен"
        assert settings.is_user_admin(_uid(user)) is False

    @pytest.mark.asyncio
    async def test_usage_without_token(self, _reset_globals):
        settings = _FakeSettingsRepository()
        _set_module_global("__authorization_service", _make_auth(settings, token="unit-test-token"))

        user = _FakeUser(id=123)
        msg = _FakeMessage(text="/add_admin", from_user=user, chat=_FakeChat())

        answer = await bp.process_add_admin_command(msg)

        assert answer.is_reply is True
        assert "Использование" in answer.reply_text
        assert settings.is_user_admin(_uid(user)) is False


class TestAuthorization:
    @pytest.mark.asyncio
    async def test_authorizes_admin(self, _reset_globals):
        user = _FakeUser(id=123)
        _set_module_global("__authorization_service", _make_auth(admin_user_id=_uid(user), token="unused-token"))

        msg = _FakeMessage(text="/add_new_jokes secret", from_user=user, chat=_FakeChat())

        assert await bp._verify_user(msg) is True

    @pytest.mark.asyncio
    async def test_rejects_non_admin(self, _reset_globals):
        _set_module_global("__authorization_service", _make_auth(token="unused-token"))

        msg = _FakeMessage(text="/add_new_jokes secret", from_user=_FakeUser(id=123), chat=_FakeChat())

        assert await bp._verify_user(msg) is False


class _FakeAuthEvent:
    def __init__(self, text, from_user=None, chat=None):
        self.text = text
        self.from_user = from_user or _FakeUser(id=1)
        self.chat = chat or _FakeChat()
        self.caption = None
        self.answers = []

    @property
    def html_text(self):
        return self.text

    async def answer(self, text):
        self.answers.append(text)


class TestAuthorizationMiddleware:
    @pytest.mark.asyncio
    async def test_blocks_unauthenticated_command(self, _reset_globals):
        _set_module_global("__authorization_service", _make_auth(token="unused-token"))
        middleware = AuthorizationMiddleware()
        called = []
        event = _FakeAuthEvent(text="/set_error_chat")

        async def handler(e, data):
            called.append(e)

        await middleware(handler, event, {})

        assert called == []
        assert event.answers == ["Твой батя пидор, сынок"]

    @pytest.mark.asyncio
    async def test_passes_authenticated_command(self, _reset_globals):
        _set_module_global("__authorization_service", _make_auth(admin_user_id=_uid(_FakeUser(id=1))))
        middleware = AuthorizationMiddleware()
        called = []
        event = _FakeAuthEvent(text="/set_error_chat unit-test-token")

        async def handler(e, data):
            called.append(e)

        await middleware(handler, event, {})

        assert called == [event]
        assert event.answers == []

    @pytest.mark.asyncio
    async def test_passes_non_authorized_command(self, _reset_globals):
        _set_module_global("__authorization_service", _make_auth(token="unused-token"))
        middleware = AuthorizationMiddleware()
        called = []
        event = _FakeAuthEvent(text="/stats")

        async def handler(e, data):
            called.append(e)

        await middleware(handler, event, {})

        assert called == [event]
        assert event.answers == []

    def test_extract_command(self):
        assert _extract_command("/add_new_jokes пароль") == "add_new_jokes"
        assert _extract_command("/add_admin@bot токен") == "add_admin"
        assert _extract_command("") == ""
        assert _extract_command(None) == ""