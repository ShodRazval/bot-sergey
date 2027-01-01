import mongomock

from application.datasource.repositories.database_stats_repository import DatabaseStatsRepository


class TestDatabaseStatsRepository:
    def _make_repo(self, command_impl):
        db = mongomock.MongoClient()["test_db"]
        # dbStats/collStats не реализованы в mongomock — подменяем команду.
        db.command = command_impl
        return DatabaseStatsRepository(db)

    def test_returns_total_and_collection_sizes(self):
        def command(command, *args):
            if command == "dbStats":
                return {"dataSize": 1024, "storageSize": 512}
            if command == "collStats":
                return {"size": 300, "storageSize": 150, "count": 7}
            raise AssertionError(f"unexpected command: {command}")

        db = mongomock.MongoClient()["test_db"]
        db["user_stats"].insert_one({"user_id": "a"})
        db["jokes"].insert_one({"hash_id": "h"})
        db.command = command
        repo = DatabaseStatsRepository(db)

        stats = repo.get_database_stats()

        assert stats.total_size == 1024
        assert stats.total_storage_size == 512
        assert {c.name for c in stats.collections} == {"user_stats", "jokes"}
        assert all(c.size == 300 and c.storage_size == 150 and c.count == 7 for c in stats.collections)

    def test_missing_keys_default_to_zero(self):
        def command(command, *args):
            return {}

        repo = self._make_repo(command)

        stats = repo.get_database_stats()

        assert stats.total_size == 0
        assert stats.total_storage_size == 0
        assert stats.collections == []