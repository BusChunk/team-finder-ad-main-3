from django.apps import AppConfig


class ProjectsConfig(AppConfig):
    """Настройки приложения ``projects``.

    Приложение описывает pet-проекты, их участников и навыки,
    необходимые проекту (вариант 3 дипломного задания).
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "projects"
    verbose_name = "Проекты"
