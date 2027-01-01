from datetime import datetime, timedelta

from application.games.konkurs_service import KonkursService


def _expire(service: KonkursService, raffle_id: int) -> None:
    """Прошедшее время старта — как будто CONTEST_SECONDS уже прошли."""
    service._KonkursService__started_at[raffle_id] = datetime.now() - timedelta(seconds=service.CONTEST_SECONDS + 1)


class TestKonkursServiceStart:
    def test_start_creates_empty_raffle(self):
        service = KonkursService()
        service.start(1)

        assert service.participants(1) == []

    def test_start_twice_keeps_participants(self):
        service = KonkursService()
        service.start(1)
        service.join(1, "user_1", "Антон")

        service.start(1)

        assert service.participants(1) == ["Антон"]

    def test_start_records_remaining_time(self):
        service = KonkursService()
        service.start(1)

        assert 0 < service.remaining_seconds(1) <= KonkursService.CONTEST_SECONDS

    def test_unknown_raffle_has_no_remaining_time(self):
        service = KonkursService()

        assert service.remaining_seconds(999) == 0
        assert service.is_expired(999) is False


class TestKonkursServiceJoin:
    def test_join_adds_participant(self):
        service = KonkursService()
        service.start(1)

        added, names = service.join(1, "user_1", "Антон")

        assert added is True
        assert names == ["Антон"]
        assert service.participants(1) == ["Антон"]

    def test_join_deduplicates_same_user(self):
        service = KonkursService()
        service.start(1)
        service.join(1, "user_1", "Антон")

        added, names = service.join(1, "user_1", "Антон")

        assert added is False
        assert names == ["Антон"]
        assert service.participants(1) == ["Антон"]

    def test_join_sorts_names(self):
        service = KonkursService()
        service.start(1)
        service.join(1, "user_1", "Антон")
        service.join(1, "user_2", "Боря")
        service.join(1, "user_3", "Вова")

        assert service.participants(1) == ["Антон", "Боря", "Вова"]

    def test_join_unknown_raffle_returns_none_names(self):
        service = KonkursService()

        added, names = service.join(999, "user_1", "Антон")

        assert added is False
        assert names is None
        assert service.participants(999) == []


class TestKonkursServiceDraw:
    def test_draw_picks_one_of_participants(self):
        service = KonkursService()
        service.start(1)
        service.join(1, "user_1", "Антон")
        service.join(1, "user_2", "Боря")

        winner = service.draw(1)

        assert winner["name"] in {"Антон", "Боря"}

    def test_draw_returns_none_for_empty_raffle(self):
        service = KonkursService()
        service.start(1)

        assert service.draw(1) is None

    def test_draw_returns_none_for_unknown_raffle(self):
        service = KonkursService()

        assert service.draw(999) is None

    def test_draw_marks_raffle_finished(self):
        service = KonkursService()
        service.start(1)
        service.join(1, "user_1", "Антон")

        service.draw(1)

        assert service.is_finished(1) is True

    def test_draw_includes_username(self):
        service = KonkursService()
        service.start(1)
        service.join(1, "user_1", "Антон", "anton")

        winner = service.draw(1)

        assert winner == {"name": "Антон", "username": "anton"}

    def test_draw_username_none_when_not_set(self):
        service = KonkursService()
        service.start(1)
        service.join(1, "user_1", "Антон")

        winner = service.draw(1)

        assert winner == {"name": "Антон", "username": None}


class TestKonkursServiceExpiry:
    def test_expired_when_time_passed(self):
        service = KonkursService()
        service.start(1)
        _expire(service, 1)

        assert service.is_expired(1) is True
        assert service.remaining_seconds(1) == 0

    def test_not_expired_before_deadline(self):
        service = KonkursService()
        service.start(1)

        assert service.is_expired(1) is False

    def test_join_still_allowed_before_expiry(self):
        service = KonkursService()
        service.start(1)

        added, names = service.join(1, "user_1", "Антон")

        assert added is True
        assert names == ["Антон"]

    def test_draw_after_expiry_returns_participant(self):
        service = KonkursService()
        service.start(1)
        service.join(1, "user_1", "Антон")
        _expire(service, 1)

        assert service.draw(1)["name"] == "Антон"
        assert service.is_finished(1) is True