"""Build deterministic genre tiles in the Find It skin visual language."""

import re
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
BACKGROUND = ROOT / "tools" / "assets" / "findit-obsidian-crimson.png"
OUTPUT = ROOT / "resources" / "media" / "genres"
FONT = Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf")
GENRES = (
    "Action", "Superhero", "Adventure", "Animation", "Children", "Comedy",
    "Crime", "Documentary", "Biography", "News", "Special Interest", "Drama",
    "Game Show", "Reality", "Talk Show", "Family", "Holiday", "Home And Garden",
    "Fantasy", "History", "Horror", "Music", "Musical", "Mystery", "Mini Series",
    "Romance", "Soap", "Science Fiction", "TV Movie", "Thriller", "Suspense",
    "War", "Sporting Event", "Western", "Anime", "Donghua", "Short", "None", "Other",
)


def slug(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_value.casefold()).strip("-") or "other"


def fitted_font(draw: ImageDraw.ImageDraw, label: str) -> ImageFont.FreeTypeFont:
    for size in range(50, 21, -2):
        font = ImageFont.truetype(str(FONT), size)
        if draw.textbbox((0, 0), label, font=font)[2] <= 530:
            return font
    return ImageFont.truetype(str(FONT), 20)


def main() -> None:
    background = Image.open(BACKGROUND).convert("RGB")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for index, label in enumerate(GENRES):
        tile = ImageOps.fit(background, (640, 640), method=Image.Resampling.LANCZOS).convert("RGBA")
        draw = ImageDraw.Draw(tile)
        # A numbered editorial mark gives every category individuality without
        # reverting to mismatched illustrative AI posters.
        number = "{:02d}".format(index + 1)
        number_font = ImageFont.truetype(str(FONT), 142)
        draw.text((54, 82), number, font=number_font, fill=(229, 9, 20, 132))
        draw.rounded_rectangle((40, 420, 600, 594), radius=22, fill=(8, 9, 11, 236))
        draw.rectangle((64, 420, 576, 425), fill=(229, 9, 20, 255))
        value = label.upper()
        font = fitted_font(draw, value)
        bounds = draw.textbbox((0, 0), value, font=font)
        x = (640 - (bounds[2] - bounds[0])) / 2
        y = 505 - (bounds[3] - bounds[1]) / 2
        draw.text((x, y), value, font=font, fill=(246, 246, 247, 255))
        tile.convert("RGB").save(
            OUTPUT / "{}.jpg".format(slug(label)), quality=92, optimize=True
        )


if __name__ == "__main__":
    main()
