import mongomock
import pytest

from application.datasource.repositories.users_stats_repository import UserStatsRepository
from application.games.balls_service import BallsService


def _make_repo_and_service():
    db = mongomock.MongoClient()["test_db"]
    repo = UserStatsRepository(db)
    return repo, BallsService(repo)


class TestBallsService:
    def test_increase_starts_from_zero_for_new_user(self, monkeypatch):
        repo, service = _make_repo_and_service()
        monkeypatch.setattr(service, "_random_delta", lambda: 10.0)
        monkeypatch.setattr(service, "_small_offset", lambda: 0.0)

        result = service.increase("user_1")

        assert result.delta == 10.0
        assert result.ball_l == 10.0
        assert result.ball_r == 10.0
        assert repo.get_ball_l("user_1") == 10.0
        assert repo.get_ball_r("user_1") == 10.0

    def test_increase_increments_left_by_delta(self, monkeypatch):
        repo, service = _make_repo_and_service()
        repo.update_balls("user_1", 0.0, 5.0)
        monkeypatch.setattr(service, "_random_delta", lambda: 3.0)
        monkeypatch.setattr(service, "_small_offset", lambda: 0.0)

        result = service.increase("user_1")

        assert result.ball_l == 8.0

    def test_right_is_left_plus_small_offset(self, monkeypatch):
        repo, service = _make_repo_and_service()
        repo.update_balls("user_1", 0.0, 5.0)
        monkeypatch.setattr(service, "_random_delta", lambda: 3.0)
        monkeypatch.setattr(service, "_small_offset", lambda: 2.5)

        result = service.increase("user_1")

        assert result.ball_l == 8.0
        assert result.ball_r == 10.5

    def test_values_never_below_zero(self, monkeypatch):
        repo, service = _make_repo_and_service()
        repo.update_balls("user_1", 0.0, 2.0)
        monkeypatch.setattr(service, "_random_delta", lambda: -10.0)
        monkeypatch.setattr(service, "_small_offset", lambda: -10.0)

        result = service.increase("user_1")

        assert result.ball_l == 0.0
        assert result.ball_r == 0.0
        assert repo.get_ball_l("user_1") == 0.0
        assert repo.get_ball_r("user_1") == 0.0


class TestBallsServiceRandomOffset:
    def test_offset_within_range_and_one_decimal(self):
        service = _make_repo_and_service()[1]

        for _ in range(5000):
            offset = service._small_offset()
            assert -BallsService.SMALL_OFFSET <= offset <= BallsService.SMALL_OFFSET
            assert round(offset, 1) == offset


class TestBallsServiceHandle:
    def test_first_call_allowed(self, monkeypatch):
        repo, service = _make_repo_and_service()
        monkeypatch.setattr(service, "_random_delta", lambda: 10.0)
        monkeypatch.setattr(service, "_small_offset", lambda: 0.0)

        message = service.handle("user_1", "Тест")

        assert "подросли" in message
        assert repo.get_ball_r("user_1") == 10.0

    def test_second_call_within_cooldown_is_blocked(self, monkeypatch):
        repo, service = _make_repo_and_service()
        monkeypatch.setattr(service, "_random_delta", lambda: 10.0)
        monkeypatch.setattr(service, "_small_offset", lambda: 0.0)

        first = service.handle("user_1", "Тест")
        second = service.handle("user_1", "Тест")

        assert "подросли" in first
        assert "Не так быстро" in second
        assert "подросли" not in second

    def test_blocked_call_does_not_change_values(self, monkeypatch):
        repo, service = _make_repo_and_service()
        monkeypatch.setattr(service, "_random_delta", lambda: 10.0)
        monkeypatch.setattr(service, "_small_offset", lambda: 0.0)

        service.handle("user_1", "Тест")
        values_after_first = (repo.get_ball_r("user_1"), repo.get_ball_l("user_1"))
        service.handle("user_1", "Тест")

        assert (repo.get_ball_r("user_1"), repo.get_ball_l("user_1")) == values_after_first


class TestBallsServiceBuildMessage:
    def _service(self):
        return _make_repo_and_service()[1]

    def test_positive_delta(self):
        text = self._service().build_message("Тест", type("R", (), {"delta": 3.0, "ball_r": 8.0, "ball_l": 11.0})())

        assert text == "Тест, твои яйца подросли на 3.0 см\nЛевое: 11.0 см | Правое: 8.0 см"

    def test_negative_delta(self):
        text = self._service().build_message("Тест", type("R", (), {"delta": -2.0, "ball_r": 0.0, "ball_l": 1.0})())

        assert text == "Тест, твои яйца усохли на -2.0 см\nЛевое: 1.0 см | Правое: отсутствует"

    def test_zero_ball_shows_absent(self):
        text = self._service().build_message("Тест", type("R", (), {"delta": 3.0, "ball_r": 5.0, "ball_l": 0.0})())

        assert text == "Тест, твои яйца подросли на 3.0 см\nЛевое: отсутствует | Правое: 5.0 см"