"""Общие валидаторы и нормализация полей пользователя."""

import re
from urllib.parse import urlparse

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

GITHUB_HOSTS = {"github.com", "www.github.com"}

PHONE_RE = re.compile(r"^(8|\+7)\d{10}$")
PHONE_ERROR = "Телефон должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX."


def normalize_phone(value: str) -> str:
    """Приводит номер к единому виду ``+7XXXXXXXXXX``."""
    return f"+7{value[-10:]}"


def validate_phone(value: str) -> str:
    """Проверяет формат телефона и возвращает нормализованное значение."""
    phone = (value or "").strip().replace(" ", "").replace("-", "")
    if not PHONE_RE.match(phone):
        raise ValidationError(PHONE_ERROR, code="invalid_phone")
    return normalize_phone(phone)


def get_phone_variants(value: str) -> list[str]:
    """Возвращает варианты записи номера для поиска дублей в БД."""
    digits = (value or "").strip()[-10:]
    return [f"+7{digits}", f"8{digits}"]


def validate_github_url(value: str) -> None:
    """Проверяет, что переданная ссылка валидна и ведёт на GitHub."""
    if not value:
        return

    URLValidator(schemes=["http", "https"])(value)

    host = urlparse(value).netloc.lower().split(":")[0]
    if host not in GITHUB_HOSTS:
        raise ValidationError(
            "Ссылка должна вести на GitHub, например https://github.com/username.",
            code="invalid_github_host",
        )
