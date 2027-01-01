import random
from datetime import datetime


class KonkursService:
    """Состояние розыгрыша «/konkurs» (в памяти бота).

    Хранит участников по идентификатору сообщения-розыгрыша, время его старта
    и флаг завершения. Запись длится CONTEST_SECONDS с момента старта, после
    чего розыгрыш автоматически завершается. Слой сервиса не зависит от aiogram.
    """

    # Длительность записи на конкурс (в секундах).
    CONTEST_SECONDS = 600

    def __init__(self):
        # raffle_id -> {user_id: {"name": str, "username": str | None}}
        self.__raffles: dict[int, dict[str, dict]] = {}
        self.__started_at: dict[int, datetime] = {}
        self.__finished: set[int] = set()

    def start(self, raffle_id: int) -> None:
        """Создаёт розыгрыш, фиксируя время старта. Повторный вызов не сбрасывает участников."""
        self.__raffles.setdefault(raffle_id, {})
        self.__started_at.setdefault(raffle_id, datetime.now())

    def remaining_seconds(self, raffle_id: int) -> int:
        """Сколько секунд осталось до закрытия записи. 0 — запись окончена."""
        started_at = self.__started_at.get(raffle_id)
        if started_at is None:
            return 0
        elapsed = (datetime.now() - started_at).total_seconds()
        return max(0, int(self.CONTEST_SECONDS - elapsed))

    def is_expired(self, raffle_id: int) -> bool:
        """Запись на конкурс уже окончена (прошло CONTEST_SECONDS)."""
        return raffle_id in self.__started_at and self.remaining_seconds(raffle_id) == 0

    def is_finished(self, raffle_id: int) -> bool:
        """Розыгрыш завершён (победитель уже разыгран)."""
        return raffle_id in self.__finished

    def join(self, raffle_id: int, user_id: str, name: str, username=None):
        """Добавляет участника.

        Возвращает кортеж `(added, names)`: `added` — True, если участник добавлен
        именно этим вызовом (False — он уже участвует); `names` — отсортированный
        список имён, либо None, если розыгрыш с таким id не был начат.
        """
        participants = self.__raffles.get(raffle_id)
        if participants is None:
            return False, None
        if user_id in participants:
            return False, self.participants(raffle_id)
        participants[user_id] = {"name": name, "username": username}
        return True, self.participants(raffle_id)

    def participants(self, raffle_id: int) -> list[str]:
        participants = self.__raffles.get(raffle_id)
        if participants is None:
            return []
        return sorted(p["name"] for p in participants.values())

    def draw(self, raffle_id: int):
        """Разыгрывает случайного участника и помечает конкурс завершённым.

        Возвращает словарь участника `{"name": str, "username": str | None}`
        либо None, если участников нет. Вызов всегда завершает конкурс —
        запись больше не принимается.
        """
        participants = self.__raffles.get(raffle_id)
        self.__finished.add(raffle_id)
        if not participants:
            return None
        return random.choice(list(participants.values()))