from pymongo.database import Database

from application.datasource.entity.database_stats import CollectionStats, DatabaseStats


class DatabaseStatsRepository:
    """Собирает общий размер БД и размеры коллекций через команды dbStats/collStats."""

    __database: Database

    def __init__(self, database: Database):
        self.__database = database

    def get_database_stats(self) -> DatabaseStats:
        db_stats = self.__database.command("dbStats")
        collections = [
            self._collection_stats(name)
            for name in self.__database.list_collection_names()
        ]
        return DatabaseStats(
            total_size=int(db_stats.get("dataSize", 0)),
            total_storage_size=int(db_stats.get("storageSize", 0)),
            collections=collections,
        )

    def _collection_stats(self, name: str) -> CollectionStats:
        stats = self.__database.command("collStats", name)
        return CollectionStats(
            name=name,
            size=int(stats.get("size", 0)),
            storage_size=int(stats.get("storageSize", 0)),
            count=int(stats.get("count", 0)),
        )