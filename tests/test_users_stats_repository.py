import mongomock

from application.datasource.repositories.users_stats_repository import UserStatsRepository


class TestUserStatsRepository:
    def _make_repo(self):
        db = mongomock.MongoClient()["test_db"]
        return UserStatsRepository(db)

    def test_find_user_returns_zero_when_missing(self):
        repo = self._make_repo()

        count = repo.find_user("no_such_user")

        assert count == 0

    def test_find_user_returns_existing_count(self):
        repo = self._make_repo()
        repo.fuck_off_inc("user_1")
        repo.fuck_off_inc("user_1")

        count = repo.find_user("user_1")

        assert count == 2