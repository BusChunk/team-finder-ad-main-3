from django.conf import settings
from django.db import models
from django.urls import reverse


class Skill(models.Model):
    """Навык, который может быть необходим проекту (вариант 3)."""

    name = models.CharField("Название навыка", max_length=124, unique=True)

    class Meta:
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Project(models.Model):
    """Pet-проект, для которого автор ищет команду."""

    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_CLOSED, "Closed"),
    ]

    name = models.CharField("Название", max_length=200)
    description = models.TextField("Описание", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Автор",
        related_name="owned_projects",
        on_delete=models.CASCADE,
    )
    created_at = models.DateTimeField("Дата публикации", auto_now_add=True)
    github_url = models.URLField("Ссылка на GitHub", blank=True)
    status = models.CharField(
        "Статус",
        max_length=6,
        choices=STATUS_CHOICES,
        default=STATUS_OPEN,
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name="Участники",
        related_name="participated_projects",
        blank=True,
    )
    skills = models.ManyToManyField(
        Skill,
        verbose_name="Необходимые навыки",
        related_name="projects",
        blank=True,
    )

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["-created_at"])]

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("projects:detail", args=[self.pk])

    @property
    def is_open(self) -> bool:
        """Открыт ли проект для новых участников."""
        return self.status == self.STATUS_OPEN

    def close(self) -> None:
        """Переводит проект в статус «закрыт»."""
        self.status = self.STATUS_CLOSED
        self.save(update_fields=["status"])
