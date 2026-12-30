import random
from dataclasses import dataclass

from application.datasource.repositories.users_stats_repository import UserStatsRepository


@dataclass(frozen=True)
class BiggerResult:
    """Результат хода /bigger: приращение и новое значение."""

    delta: float
    length: float


class BiggerService:
    """Игровая логика команды /bigger.

    Добавляет к свойству пользователя dick_length случайное число из диапазона
    [-100; 100] и возвращает приращение и новое значение. Значения всегда
    хранятся с одной цифрой после запятой. Слой сервиса не зависит от aiogram.

    Приращение генерируется взвешенным двухэтапным способом: с вероятностью
    NEAR_ZERO_PROB берётся маленькое значение из узкой полосы вокруг CENTER
    (по умолчанию +5), а в остальных случаях — из полного диапазона. Основная
    масса сосредоточена у CENTER, малые отклонения выпадают заметно чаще больших.
    """

    # Диапазон случайного приращения (включительно).
    MIN_DELTA = -100
    MAX_DELTA = 100

    # Центр основной массы распределения.
    CENTER = 5

    # Вес «маленького» приращения: с вероятностью NEAR_ZERO_PROB значение берётся
    # из узкой полосы вокруг CENTER, иначе — из полного диапазона.
    NEAR_ZERO_PROB = 0.97
    NEAR_ZERO_RADIUS = 10

    def __init__(self, users_repository: UserStatsRepository):
        self.__users_repository = users_repository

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

    def _random_delta(self) -> float:
        """Концентрирует вероятность у CENTER (по умолчанию +5).

        С вероятностью NEAR_ZERO_PROB значение берётся из узкой полосы
        [CENTER − NEAR_ZERO_RADIUS; CENTER + NEAR_ZERO_RADIUS] вокруг центра,
        иначе — из полного диапазона [MIN_DELTA; MAX_DELTA]. Основная масса
        значений сосредоточена у CENTER.
        """
        if random.random() < self.NEAR_ZERO_PROB:
            low = self.CENTER - self.NEAR_ZERO_RADIUS
            high = self.CENTER + self.NEAR_ZERO_RADIUS
            return round(random.uniform(low, high), 1)
        return round(random.uniform(self.MIN_DELTA, self.MAX_DELTA), 1)