import mongomock
import pytest

from application.datasource.repositories.users_stats_repository import UserStatsRepository
from application.games.bigger_service import BiggerResult, BiggerService


def _make_repo_and_service():
    db = mongomock.MongoClient()["test_db"]
    repo = UserStatsRepository(db)
    return repo, BiggerService(repo)


class TestBiggerService:
    def test_increase_starts_from_zero_for_new_user(self, monkeypatch):
        repo, service = _make_repo_and_service()
        monkeypatch.setattr(service, "_random_delta", lambda: 25.0)

        result = service.increase("user_1")

        assert result.delta == 25.0
        assert result.length == 25.0
        assert repo.get_dick_length("user_1") == 25.0

    def test_increase_adds_to_current_value(self, monkeypatch):
        repo, service = _make_repo_and_service()
        repo.update_dick_length("user_1", 10.0)
        monkeypatch.setattr(service, "_random_delta", lambda: -30.0)

        result = service.increase("user_1")

        assert result.delta == -30.0
        assert result.length == -20.0
        assert repo.get_dick_length("user_1") == -20.0

    def test_result_has_one_decimal_place(self, monkeypatch):
        repo, service = _make_repo_and_service()
        repo.update_dick_length("user_1", 10.05)
        # _random_delta в проде всегда возвращает значение с одной цифрой после запятой.
        monkeypatch.setattr(service, "_random_delta", lambda: 0.6)

        result = service.increase("user_1")

        assert result.delta == 0.6
        assert round(result.length, 1) == result.length

    @pytest.mark.parametrize("delta,current,expected", [
        (100, 0.0, 100.0),
        (-100, 50.0, -50.0),
        (37, 8.0, 45.0),
    ])
    def test_accumulates_correctly(self, monkeypatch, delta, current, expected):
        repo, service = _make_repo_and_service()
        repo.update_dick_length("user_1", current)
        monkeypatch.setattr(service, "_random_delta", lambda: delta)

        result = service.increase("user_1")

        assert result.delta == delta
        assert result.length == expected


class TestBiggerServiceRandomDelta:
    def _service(self):
        return _make_repo_and_service()[1]

    def test_always_within_full_range_and_one_decimal(self):
        service = self._service()

        for _ in range(5000):
            delta = service._random_delta()
            assert BiggerService.MIN_DELTA <= delta <= BiggerService.MAX_DELTA
            assert round(delta, 1) == delta

    def test_weight_shifted_strongly_toward_center(self):
        """Большая часть значений лежит в узкой полосе вокруг CENTER."""
        service = self._service()

        near_center = sum(
            abs(service._random_delta() - BiggerService.CENTER) <= BiggerService.NEAR_ZERO_RADIUS
            for _ in range(20000)
        )
        at_edge = sum(
            abs(service._random_delta()) >= 90
            for _ in range(20000)
        )

        # ~90% попадает в полосу CENTER ± RADIUS, а на край (±90+) приходится ~0.5%.
        assert near_center > at_edge * 50

    def test_mean_is_near_center(self):
        service = self._service()

        samples = [service._random_delta() for _ in range(20000)]
        mean = sum(samples) / len(samples)

        assert abs(mean - BiggerService.CENTER) < 1.0


class TestBiggerServiceBuildMessage:
    def _service(self):
        return _make_repo_and_service()[1]

    def test_positive_total_uses_masculine_words(self):
        text = self._service().build_message(
            "Тест", BiggerResult(delta=25.0, length=40.0)
        )

        assert text == "Хуй Тест подрос на 25.0 см\nОбщая длинна: 40.0 см"

    def test_negative_total_uses_feminine_words(self):
        text = self._service().build_message(
            "Тест", BiggerResult(delta=-30.0, length=-10.0)
        )

        assert text == "Пизда Тест подросла на -30.0 см\nОбщая глубина: -10.0 см"

    def test_positive_total_overrides_negative_delta(self):
        """Род слов определяется знаком итога, а не приращения."""
        text = self._service().build_message(
            "Тест", BiggerResult(delta=-5.0, length=15.0)
        )

        assert text == "Хуй Тест подрос на -5.0 см\nОбщая длинна: 15.0 см"


class TestBiggerServiceHandle:
    def test_first_call_allowed_and_updates_length(self, monkeypatch):
        repo, service = _make_repo_and_service()
        monkeypatch.setattr(service, "_random_delta", lambda: 10.0)

        message = service.handle("user_1", "Тест")

        assert "подрос" in message
        assert repo.get_dick_length("user_1") == 10.0

    def test_second_call_within_cooldown_is_blocked(self, monkeypatch):
        repo, service = _make_repo_and_service()
        monkeypatch.setattr(service, "_random_delta", lambda: 10.0)

        first = service.handle("user_1", "Тест")
        second = service.handle("user_1", "Тест")

        assert "подрос" in first
        assert "Не так быстро" in second
        assert "подрос" not in second

    def test_blocked_call_does_not_change_length(self, monkeypatch):
        repo, service = _make_repo_and_service()
        monkeypatch.setattr(service, "_random_delta", lambda: 10.0)

        service.handle("user_1", "Тест")
        value_after_first = repo.get_dick_length("user_1")
        service.handle("user_1", "Тест")

        assert repo.get_dick_length("user_1") == value_after_first


class TestBiggerServiceCooldown:
    def _service(self):
        return _make_repo_and_service()[1]

    def test_remaining_seconds_none_is_zero(self):
        assert self._service()._remaining_seconds(None) == 0

    def test_remaining_seconds_resets_after_cooldown(self):
        import datetime as _dt

        service = self._service()
        last = _dt.datetime.now() - _dt.timedelta(seconds=service.COOLDOWN_SECONDS)

        assert service._remaining_seconds(last) == 0

    def test_remaining_seconds_positive_within_cooldown(self):
        import datetime as _dt

        service = self._service()
        last = _dt.datetime.now() - _dt.timedelta(seconds=60)

        assert 0 < service._remaining_seconds(last) <= service.COOLDOWN_SECONDS

    def test_format_remaining(self):
        service = self._service()

        assert service._format_remaining(30) == "30 сек"
        assert service._format_remaining(125) == "2 мин 5 сек"

    def test_blocked_message(self):
        service = self._service()

        assert service._blocked_message("Тест", 125) == "Не так быстро, Тест! Подожди 2 мин 5 сек"