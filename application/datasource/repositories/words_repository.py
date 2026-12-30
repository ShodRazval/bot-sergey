from pymongo.collection import Collection

from application.datasource.entity.words_data import Words
from application.datasource.entity_names import WordsNames



init_joke_trigers = ['анек', 'fytr', 'anek', 'шутк', 'преко', 'прико', 'joke', 'джоук']
init_foul_lang_trigers = ['[xхh](?:.?.?)[yуu](?:.?.?)[йiyеe]','пизд','жоп','нах','пезд','бля[д|т]','гандон','гнид','говн','дроч','еба','ебн','ебы','епт','ёба','ёбн','ёбы','ёпт','залуп','конч','лох','мраз','муда','педик','пидор','пидр','пизд','поскуд','сать','сосать','сука','уебан','хер','хуё','хует','хуит','хуя','шалав','шлюх','пидар','чмо','говн','гомн','жоп','сран','соси','соса','понос','панос','гадос','пенис','дура','дуры','рухля','толст']
init_greet_trigers = ['ghbd', 'прив', 'хай', 'hi', 'hello', 'хэло']

__my_name = ['серж', 'серг', 'serg', 'сереж', 'серёж', 'серый', 'serj', 'serej']


class WordsRepository:
    __trigger_words_collection: Collection[Words]

    def __init__(self, mongo_connection):
        self.__trigger_words_collection = mongo_connection[WordsNames.COLLECTION]
        self.update_joke_triggers(init_joke_trigers)
        self.update_greetings_triggers(init_greet_trigers)
        self.update_foul_triggers(init_foul_lang_trigers)

        # self.__foul_lang_collection = mongo_connection[self.__foul_lang_collection_name]

    def get_greet_triggers(self) -> list:
        return self.__trigger_words_collection.find_one({WordsNames.GROUP_FIELD: WordsNames.GREETINGS_GROUP})[WordsNames.GREETINGS_GROUP]

    def get_foul_triggers(self) -> list:
        return self.__trigger_words_collection.find_one({WordsNames.GROUP_FIELD: WordsNames.FOUL_LANG_GROUP})[WordsNames.FOUL_LANG_GROUP]

    def get_joke_triggers(self) -> list:
        return self.__trigger_words_collection.find_one({WordsNames.GROUP_FIELD: WordsNames.JOKE_TRIGGERS_GROUP})[WordsNames.JOKE_TRIGGERS_GROUP]
        # triggers = self.__joke_trigger_collection.find()
        # return triggers[self.__foul_lang_collection_name]

    def update_joke_triggers(self, data: list):
        json_data = data_to_document(WordsNames.JOKE_TRIGGERS_GROUP, data)
        self.__trigger_words_collection.update_one(
            {WordsNames.GROUP_FIELD: WordsNames.JOKE_TRIGGERS_GROUP},
            json_data,
            upsert=True
        )

    def update_greetings_triggers(self, data: list):
        json_data = data_to_document(WordsNames.GREETINGS_GROUP, data)
        self.__trigger_words_collection.update_one(
            {WordsNames.GROUP_FIELD: WordsNames.GREETINGS_GROUP},
            json_data,
            upsert=True
        )

    def update_foul_triggers(self, data: list):
        json_data = data_to_document(WordsNames.FOUL_LANG_GROUP, data)
        self.__trigger_words_collection.update_one(
            {WordsNames.GROUP_FIELD: WordsNames.FOUL_LANG_GROUP},
            json_data,
            upsert=True
        )


def data_to_document(words_group: str, data: list):
    return {"$addToSet": {words_group: {"$each": data}}}