from dataclasses import dataclass

from application.datasource.repositories.users_stats_repository import UserStatsRepository
from application.games.base_game_service import BaseGameService


@dataclass(frozen=True)
class BiggerResult:
    """Результат хода /bigger: приращение и новое значение."""

    delta: float
    length: float


class BiggerService(BaseGameService):
    """Игровая логика команды /bigger.

    Добавляет к свойству пользователя dick_length случайное число из диапазона
    [-100; 100] и возвращает приращение и новое значение. Значения всегда
    хранятся с одной цифрой после запятой. Слой сервиса не зависит от aiogram.
    """

    def __init__(self, users_repository: UserStatsRepository):
        self.__users_repository = users_repository

    def handle(self, user_id: str, user_name: str) -> str:
        """Выполняет ход /bigger и возвращает готовое сообщение для пользователя.

        Проверяет кулдаун по времени последнего вызова (хранится в репозитории):
        если он не истёк — возвращает сообщение-отказ, иначе увеличивает размер
        и возвращает сообщение-результат.
        """
        last_time = self.__users_repository.get_last_bigger_time(user_id)
        remaining = self._remaining_seconds(last_time)
        if remaining > 0:
            return self._blocked_message(user_name, remaining)
        result = self.increase(user_id)
        return self.build_message(user_name, result)

    def increase(self, user_id: str) -> BiggerResult:
        current = self.__users_repository.get_dick_length(user_id)
        delta = self._random_delta()
        new_value = round(current + delta, 1)
        self.__users_repository.update_dick_length(user_id, new_value)
        return BiggerResult(delta=delta, length=new_value)

    def build_message(self, user_name: str, result: BiggerResult) -> str:
        """Составляет ответ /bigger, подбирая род слов по знаку числа.

        При положительном приращении — мужской род (Хуй/подрос), при
        отрицательном — женский (Пизда/подросла). «Длинна/глубина» на второй
        строке выбирается по знаку итогового значения.
        """
        if result.delta >= 0:
            noun, verb = "Хуй", "подрос"
        else:
            noun, verb = "Пизда", "подросла"

        if result.length >= 0:
            measure = "длинна"
        else:
            measure = "глубина"

        return (
            f'{noun} {user_name} {verb} на {result.delta:.1f} см\n'
            f'Общая {measure}: {result.length:.1f} см'
        )