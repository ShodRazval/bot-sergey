import random
from datetime import datetime


class BaseGameService:
    """Общая логика игровых команд (/bigger, /balls).

    Содержит генерацию смещённого к нулю приращения и проверку кулдауна
    (не чаще одного срабатывания на пользователя). Слой сервиса не зависит
    от aiogram.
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

    # Кулдаун команды: не чаще одного срабатывания на пользователя в N секунд.
    COOLDOWN_SECONDS = 600

    def _random_delta(self) -> float:
        """Концентрирует вероятность у CENTER.

        С вероятностью NEAR_ZERO_PROB значение берётся из узкой полосы
        [CENTER − NEAR_ZERO_RADIUS; CENTER + NEAR_ZERO_RADIUS] вокруг центра,
        иначе — из полного диапазона [MIN_DELTA; MAX_DELTA].
        """
        if random.random() < self.NEAR_ZERO_PROB:
            low = self.CENTER - self.NEAR_ZERO_RADIUS
            high = self.CENTER + self.NEAR_ZERO_RADIUS
            return round(random.uniform(low, high), 1)
        return round(random.uniform(self.MIN_DELTA, self.MAX_DELTA), 1)

    def _remaining_seconds(self, last_time) -> int:
        """Сколько секунд осталось до разрешённого следующего срабатывания."""
        if last_time is None:
            return 0
        elapsed = (datetime.now() - last_time).total_seconds()
        return max(0, int(self.COOLDOWN_SECONDS - elapsed))

    def _blocked_message(self, user_name: str, remaining: int) -> str:
        return f'Не так быстро, {user_name}! Подожди {self._format_remaining(remaining)}'

    def _format_remaining(self, seconds: int) -> str:
        minutes, sec = divmod(seconds, 60)
        if minutes:
            return f'{minutes} мин {sec} сек'
        return f'{sec} сек'