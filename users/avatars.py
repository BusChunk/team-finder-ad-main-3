"""Генерация аватара пользователя по умолчанию.

При создании пользователя аватар не приходит из формы, поэтому он
генерируется автоматически: первая буква имени на однотонном фоне.
Цвета фона подобраны приглушёнными, чтобы белая буква читалась,
а карточка не выглядела слишком контрастно.
"""

import random
import uuid
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

AVATAR_SIZE = 300
FONT_PATH = settings.BASE_DIR / "static" / "fonts" / (
    "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
)
LETTER_COLOR = (255, 255, 255)

# Приглушённая палитра: средняя насыщенность и низкая яркость,
# поэтому белая буква всегда контрастна, но фон не «кричит».
BACKGROUND_COLORS = (
    (91, 124, 153),
    (122, 158, 126),
    (166, 124, 82),
    (140, 122, 169),
    (110, 140, 160),
    (143, 158, 107),
    (168, 115, 127),
    (120, 130, 145),
    (155, 137, 110),
    (118, 145, 137),
)


def _first_letter(name: str) -> str:
    """Возвращает первую букву имени в верхнем регистре."""
    for char in (name or "").strip():
        if char.isalnum():
            return char.upper()
    return "?"


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    """Загружает шрифт проекта, при недоступности — шрифт Pillow по умолчанию."""
    try:
        return ImageFont.truetype(str(FONT_PATH), size=size)
    except OSError:  # pragma: no cover - резервный вариант на случай отсутствия шрифта
        return ImageFont.load_default()


def build_avatar_content(name: str) -> ContentFile:
    """Создаёт PNG-файл с аватаром и возвращает его как ``ContentFile``."""
    letter = _first_letter(name)
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), random.choice(BACKGROUND_COLORS))
    draw = ImageDraw.Draw(image)
    font = _load_font(int(AVATAR_SIZE * 0.45))

    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    position = (
        (AVATAR_SIZE - (right - left)) / 2 - left,
        (AVATAR_SIZE - (bottom - top)) / 2 - top,
    )
    draw.text(position, letter, font=font, fill=LETTER_COLOR)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"avatar_{uuid.uuid4().hex}.png")
