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

    def test_dick_length_zero_when_missing(self):
        repo = self._make_repo()

        assert repo.get_dick_length("no_such_user") == 0.0

    def test_update_and_get_dick_length(self):
        repo = self._make_repo()

        repo.update_dick_length("user_1", 15.3)

        assert repo.get_dick_length("user_1") == 15.3

    def test_update_overwrites_previous_dick_length(self):
        repo = self._make_repo()
        repo.update_dick_length("user_1", 10.0)
        repo.update_dick_length("user_1", -25.7)

        assert repo.get_dick_length("user_1") == -25.7

    def test_last_bigger_time_none_when_missing(self):
        repo = self._make_repo()

        assert repo.get_last_bigger_time("no_such_user") is None

    def test_update_dick_length_stamps_last_bigger_time(self):
        repo = self._make_repo()

        repo.update_dick_length("user_1", 15.3)

        last_time = repo.get_last_bigger_time("user_1")
        assert last_time is not None

    def test_get_last_bigger_time_unchanged_by_other_updates(self):
        """Прочие записи (fuck_off_inc) не трогают last_bigger_time."""
        repo = self._make_repo()
        repo.fuck_off_inc("user_1")

        assert repo.get_last_bigger_time("user_1") is None

    def test_ball_values_zero_when_missing(self):
        repo = self._make_repo()

        assert repo.get_ball_r("no_such_user") == 0.0
        assert repo.get_ball_l("no_such_user") == 0.0

    def test_update_and_get_balls(self):
        repo = self._make_repo()

        repo.update_balls("user_1", 10.5, 20.5)

        assert repo.get_ball_r("user_1") == 10.5
        assert repo.get_ball_l("user_1") == 20.5

    def test_update_balls_stamps_last_balls_time(self):
        repo = self._make_repo()

        repo.update_balls("user_1", 10.5, 20.5)

        assert repo.get_last_balls_time("user_1") is not None

    def test_last_balls_time_none_when_missing(self):
        repo = self._make_repo()

        assert repo.get_last_balls_time("no_such_user") is None