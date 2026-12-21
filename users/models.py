from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.urls import reverse

from users.avatars import build_avatar_content
from users.managers import UserManager
from users.validators import normalize_phone


class User(AbstractBaseUser, PermissionsMixin):
    """Пользователь платформы TeamFinder.

    Идентификатор пользователя — email, поэтому наследуемся от
    ``AbstractBaseUser`` и описываем только нужные по заданию поля.
    """

    email = models.EmailField("Адрес электронной почты", unique=True)
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField("Аватар", upload_to="avatars/", blank=True)
    phone = models.CharField("Телефон", max_length=12, unique=True)
    github_url = models.URLField("Ссылка на GitHub", blank=True)
    about = models.TextField("О себе", max_length=256, blank=True)
    is_active = models.BooleanField("Активный", default=True)
    is_staff = models.BooleanField("Администратор", default=False)
    date_joined = models.DateTimeField("Дата регистрации", auto_now_add=True)
    favorites = models.ManyToManyField(
        "projects.Project",
        verbose_name="Избранные проекты",
        related_name="interested_users",
        blank=True,
    )

    objects = UserManager()

    EMAIL_FIELD = "email"
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname", "phone"]

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["-date_joined", "-id"]

    def __str__(self) -> str:
        full_name = f"{self.name} {self.surname}".strip()
        return full_name or self.email

    def get_full_name(self) -> str:
        """Возвращает имя и фамилию пользователя."""
        return f"{self.name} {self.surname}".strip()

    def get_short_name(self) -> str:
        """Возвращает имя пользователя."""
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("users:detail", args=[self.pk])

    def save(self, *args, **kwargs):
        """Генерирует аватар и нормализует телефон перед сохранением."""
        if self.phone:
            self.phone = normalize_phone(self.phone)
        if not self.avatar:
            content = build_avatar_content(self.name or self.email)
            self.avatar.save(content.name, content, save=False)
        super().save(*args, **kwargs)
