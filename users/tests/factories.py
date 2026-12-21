"""Вспомогательные фабрики объектов для тестов."""

import itertools

from users.models import User

_sequence = itertools.count(1)


def make_user(**kwargs) -> User:
    """Создаёт пользователя с уникальными email и телефоном."""
    number = next(_sequence)
    defaults = {
        "email": f"user{number}@example.com",
        "name": "Иван",
        "surname": "Петров",
        "phone": f"+7900{number:07d}",
        "about": "Тестовый пользователь",
    }
    defaults.update(kwargs)
    password = defaults.pop("password", "StrongPass123")
    return User.objects.create_user(password=password, **defaults)
