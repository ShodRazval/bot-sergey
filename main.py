import os

import configuration
from application.datasource.repositories.repositories import MongoRepositories
from application.flow.authorization_service import AuthorizationService
from application.flow.config import init_flow_context, create_public_chain
from application.flow.jokes_processing_service import JokesProcessingService
from application.games.bigger_service import BiggerService
from application.games.balls_service import BallsService
from application.games.konkurs_service import KonkursService
from application.telegram_bot.bot_controller import run_bot
from application.telegram_bot.bot_processor import init_processor
from application.telegram_bot.jokes_processor import init_jokes_processor
from application.telegram_bot.konkurs_processor import init_konkurs_processor
from application.telegram_bot.system_processor import init_system_processor


def main():
    # Init datasource
    repositories = MongoRepositories.instance()

    init_flow_context(repositories.get_jokes_repository(), repositories.get_words_repository())

    jokes_processing_service = JokesProcessingService(repositories.get_jokes_repository())
    authorization_service = AuthorizationService(
        repositories.get_settings_repository(),
        os.environ.get('UPDATE_JOKES_TOKEN'),
    )
    bigger_service = BiggerService(repositories.get_users_repository())
    balls_service = BallsService(repositories.get_users_repository())
    public_chain = create_public_chain()

    init_processor(
        repositories.get_jokes_repository(),
        repositories.get_users_repository(),
        repositories.get_words_repository(),
        public_chain,
        authorization_service,
        bigger_service,
        balls_service,
    )
    init_system_processor(
        repositories.get_settings_repository(),
        repositories.get_database_stats_repository(),
        authorization_service,
        public_chain,
    )
    init_jokes_processor(jokes_processing_service)

    init_konkurs_processor(KonkursService())

    # Start bot
    run_bot()


if __name__ == "__main__":
    main()
