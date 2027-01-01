from dataclasses import dataclass


@dataclass(frozen=True)
class CollectionStats:
    """Размер одной коллекции из команды collStats."""

    name: str
    size: int
    storage_size: int
    count: int


@dataclass(frozen=True)
class DatabaseStats:
    """Итоговая статистика по БД и её коллекциям."""

    total_size: int
    total_storage_size: int
    collections: list[CollectionStats]