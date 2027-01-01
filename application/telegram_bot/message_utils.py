division_remainder = (2, 3, 4)

import hashlib


def get_word_form(count):
    if count % 10 in division_remainder:
        return 'раза'
    else:
        return 'раз'


def format_bytes(size: int) -> str:
    """Форматирует размер в байтах в человекочитаемый вид (Б/КБ/МБ/ГБ)."""
    value = float(size)
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if value < 1024 or unit == "ГБ":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} ГБ"


def get_user_first_name(message):
    return get_user_first_name_from_user(message.from_user)


def get_user_first_name_from_user(user) -> str:
    """Имя пользователя напрямую из объекта user (без message)."""
    user_name = getattr(user, "first_name", None)
    if user_name is None:
        user_name = getattr(user, "username", None)
    return user_name


def get_text(message):
    return str(message.text).lower()


def get_user_id(message):
    """Стабильный идентификатор пользователя — хеш из нескольких уникальных параметров.

    Использует Telegram-идентификатор, username, имя и фамилию, чтобы идентификатор
    был менее предсказуемым, чем голый user.id.
    """
    return get_user_id_from_user(message.from_user)


def get_user_id_from_user(user) -> str:
    """Стабильный идентификатор пользователя напрямую из объекта user (без message)."""
    parts = [
        getattr(user, "id", ""),
        getattr(user, "username", ""),
        getattr(user, "first_name", ""),
        getattr(user, "last_name", ""),
    ]
    raw = "\x1f".join(str(part) for part in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def is_contain(text, words):
    text_lower_case = text.lower()
    for word in words:
        if text_lower_case.find(word) != -1: return True
    return False