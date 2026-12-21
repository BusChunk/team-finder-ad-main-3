from django.apps import AppConfig


class UsersConfig(AppConfig):
    """Настройки приложения ``users``.

    Приложение отвечает за всё, что связано с участниками платформы:
    регистрацию, аутентификацию, публичный профиль и его редактирование.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "users"
    verbose_name = "Пользователи"
