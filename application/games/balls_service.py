import random
from dataclasses import dataclass

from application.datasource.repositories.users_stats_repository import UserStatsRepository
from application.games.base_game_service import BaseGameService


@dataclass(frozen=True)
class BallsResult:
    """Результат хода /balls: приращение левого и новые значения обоих яиц."""

    delta: float
    ball_r: float
    ball_l: float


def format_ball(value: float) -> str:
    """Форматирует размер яйца: ноль → «отсутствует», иначе значение в см."""
    if value == 0.0:
        return "отсутствует"
    return f'{value:.1f} см'


class BallsService(BaseGameService):
    """Игровая логика команды /balls.

    Левое яйцо инкрементируется общим случайным приращением, правое — равно
    левому плюс небольшое смещение в диапазоне [−SMALL_OFFSET; SMALL_OFFSET]
    (чуть больше или меньше левого). Оба значения не могут быть меньше нуля.
    Слой сервиса не зависит от aiogram.
    """

    # Максимальное смещение правого яйца относительно левого.
    SMALL_OFFSET = 5

    def __init__(self, users_repository: UserStatsRepository):
        self.__users_repository = users_repository

    def handle(self, user_id: str, user_name: str) -> str:
        """Выполняет ход /balls и возвращает готовое сообщение.

        Проверяет кулдаун по времени последнего вызова: если он не истёк —
        возвращает сообщение-отказ, иначе меняет размеры яиц и возвращает
        сообщение-результат.
        """
        last_time = self.__users_repository.get_last_balls_time(user_id)
        remaining = self._remaining_seconds(last_time)
        if remaining > 0:
            return self._blocked_message(user_name, remaining)
        result = self.increase(user_id)
        return self.build_message(user_name, result)

    def increase(self, user_id: str) -> BallsResult:
        current_l = self.__users_repository.get_ball_l(user_id)
        delta = self._random_delta()
        new_l = self._clamp(current_l + delta)
        new_r = self._clamp(new_l + self._small_offset())
        self.__users_repository.update_balls(user_id, new_r, new_l)
        return BallsResult(delta=delta, ball_r=new_r, ball_l=new_l)

    def build_message(self, user_name: str, result: BallsResult) -> str:
        """Составляет ответ /balls с приращением и итогами обоих яиц."""
        if result.delta >= 0:
            verb = "подросли"
        else:
            verb = "усохли"
        return (
            f'{user_name}, твои яйца {verb} на {result.delta:.1f} см\n'
            f'Левое: {format_ball(result.ball_l)} | Правое: {format_ball(result.ball_r)}'
        )

    def _small_offset(self) -> float:
        """Небольшое смещение правого яйца относительно левого: [−SMALL_OFFSET; SMALL_OFFSET]."""
        return round(random.uniform(-self.SMALL_OFFSET, self.SMALL_OFFSET), 1)

    @staticmethod
    def _clamp(value: float) -> float:
        """Округляет до одной цифры после запятой и не даёт уйти ниже нуля."""
        return max(0.0, round(value, 1))