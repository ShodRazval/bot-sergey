import mongomock

from application.datasource.repositories.settings_repository import SettingsRepository


class TestSettingsRepository:
    def _make_repo(self):
        db = mongomock.MongoClient()["test_db"]
        return SettingsRepository(db)

    def test_error_chat_id_zero_when_not_set(self):
        repo = self._make_repo()

        assert repo.get_error_chat_id() == 0

    def test_set_and_get_error_chat_id(self):
        repo = self._make_repo()

        repo.set_error_chat_id(123456)

        assert repo.get_error_chat_id() == 123456

    def test_set_overwrites_previous_chat(self):
        repo = self._make_repo()
        repo.set_error_chat_id(111)
        repo.set_error_chat_id(222)

        assert repo.get_error_chat_id() == 222

    def test_set_keeps_single_settings_document(self):
        repo = self._make_repo()
        repo.set_error_chat_id(123)
        repo.set_error_chat_id(456)

        docs = list(repo._SettingsRepository__settings_collection.find({}))

        assert len(docs) == 1
        assert docs[0]["error_chat_id"] == 456