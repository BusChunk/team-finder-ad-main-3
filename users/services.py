from users.models import User
from users.validators import get_phone_variants, normalize_phone


def build_placeholder_phone(email: str) -> str:
    """Подбирает свободный номер телефона на основе email.

    Телефон обязателен и уникален в модели, но форма регистрации по заданию
    его не запрашивает: настоящий номер пользователь указывает в профиле.
    """
    digits = "".join(char for char in email if char.isdigit())[:10].ljust(10, "0")
    candidate = normalize_phone(digits)

    suffix = 0
    while User.objects.filter(phone__in=get_phone_variants(candidate)).exists():
        suffix += 1
        candidate = normalize_phone(f"{digits[:6]}{suffix:04d}")

    return candidate
