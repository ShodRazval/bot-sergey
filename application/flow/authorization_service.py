from application.datasource.repositories.settings_repository import SettingsRepository


class AuthorizationService:
    """Авторизация пользователя по статусу администратора.

    Администратором пользователь становится через команду /add_admin, предъявив
    значение глобального токена UPDATE_JOKES_TOKEN. Не зависит от aiogram:
    принимает user_id и репозиторий настроек при инициализации.
    """

    def __init__(self, settings_repository: SettingsRepository, update_jokes_token: str):
        self.__settings_repository = settings_repository
        self.__update_jokes_token = update_jokes_token

    def verify(self, user_id: str) -> bool:
        """True, если пользователь является администратором."""
        return self.__settings_repository.is_user_admin(user_id)

    def add_admin(self, user_id: str, token: str) -> bool:
        """Делает пользователя администратором, если предъявлен верный токен."""
        if token != self.__update_jokes_token:
            return False
        self.__settings_repository.set_user_admin(user_id)
        return True

    @staticmethod
    def extract_token(text: str | None) -> str:
        """Возвращает аргумент команды (всё после пробела) либо пустую строку."""
        if not text:
            return ""
        parts = text.strip().split(maxsplit=1)
        if len(parts) < 2:
            return ""
        return parts[1].strip()