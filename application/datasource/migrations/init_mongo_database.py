import os
from pymongo.database import Database
from pymongo import MongoClient

from application.datasource.entity_names import JokesNames, UsersNames, WordsNames, UserSettingsNames

__database_name = os.environ.get('MONGO_DATABASE_NAME')
__username = os.environ.get('MONGO_DB_USERNAME')
__password = os.environ.get('MONGO_DB_PASSWORD')
__host = os.environ.get('MONGO_HOST')
__port = os.environ.get('MONGO_PORT')

__data_base_connection: Database
__mongo_client: MongoClient


def init_db():
    mongo_client = MongoClient(host=__host,
                               port=int(__port),
                               username=__username,
                               password=__password,
                               authMechanism='SCRAM-SHA-256')

    bot_serega_db_connection: Database

    if __database_name not in mongo_client.list_database_names():
        print(f'Warn! DataBase <{__database_name}> does not exist!')
        bot_serega_db_connection = mongo_client[__database_name]
    else:
        bot_serega_db_connection = mongo_client.get_database(__database_name)

    users_collection = bot_serega_db_connection[UsersNames.COLLECTION]
    jokes_collection = bot_serega_db_connection[JokesNames.COLLECTION]
    words_collection = bot_serega_db_connection[WordsNames.COLLECTION]
    user_settings_collection = bot_serega_db_connection[UserSettingsNames.COLLECTION]

    users_collection.create_index([(UsersNames.USER_ID_FIELD, 1)], name=UsersNames.USER_ID_INDEX, unique=True)
    jokes_collection.create_index([(JokesNames.HASH_FIELD, 1)], name=JokesNames.HASH_INDEX, unique=True)
    user_settings_collection.create_index([(UserSettingsNames.USER_ID_FIELD, 1)],
                                          name=UserSettingsNames.USER_ID_INDEX, unique=True)

    global __data_base_connection, __mongo_client
    __mongo_client = mongo_client
    __data_base_connection = bot_serega_db_connection


def get_mongo_connection():
    global __data_base_connection
    return __data_base_connection


def get_mongo_client():
    global __mongo_client
    return __mongo_client

