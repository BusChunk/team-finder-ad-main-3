import random
import uuid
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

from users.constants import AVATAR_SIZE

FONT_PATH = settings.BASE_DIR / "static" / "fonts" / (
    "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
)
LETTER_COLOR = (255, 255, 255)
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


def get_first_letter(name: str) -> str:
    for char in (name or "").strip():
        if char.isalnum():
            return char.upper()
    return "?"


def load_font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(FONT_PATH), size=size)
    except OSError:  # pragma: no cover
        return ImageFont.load_default()


def build_avatar_content(name: str) -> ContentFile:
    letter = get_first_letter(name)
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), random.choice(BACKGROUND_COLORS))
    draw = ImageDraw.Draw(image)
    font = load_font(int(AVATAR_SIZE * 0.45))

    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    position = (
        (AVATAR_SIZE - (right - left)) / 2 - left,
        (AVATAR_SIZE - (bottom - top)) / 2 - top,
    )
    draw.text(position, letter, font=font, fill=LETTER_COLOR)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"avatar_{uuid.uuid4().hex}.png")


def assign_default_avatar(user) -> None:
    """Проставляет сгенерированный аватар, если у пользователя его ещё нет."""
    if not user.avatar:
        user.avatar = build_avatar_content(user.name or user.email)
