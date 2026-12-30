from application.dataset_api.parse_utils import parse_html_jokes
from application.datasource.repositories.jokes_repository import JokesRepository
from application.telegram_bot.bot_dto import BotAnswer


class JokesProcessingService:
    """Бизнес-логика обработки документов с анекдотами: парсинг и добавление в БД.

    Слой Telegram (bot_processor) отвечает за скачивание файлов и буферизацию
    альбомов, а этот сервис — за собственно обработку содержимого документов.
    """

    def __init__(self, jokes_repository: JokesRepository):
        self.__jokes_repository = jokes_repository

    def process_files(self, files) -> BotAnswer:
        """Парсит переданные файлы и добавляет анекдоты в БД.

        Возвращает агрегированный ответ с количеством недобавленных анекдотов.
        """
        total_jokes = 0
        unprocessed_count = 0
        for file in files:
            jokes = parse_html_jokes(file)
            total_jokes += len(jokes)
            unprocessed_count += self.__jokes_repository.insert_jokes_dataset(jokes)

        bot_answer = BotAnswer()
        bot_answer.set_reply(f'Не получилось добавить {unprocessed_count} из {total_jokes}')
        return bot_answer