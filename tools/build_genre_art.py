"""Build Kodi genre tiles from the generated Find It genre-art atlas."""

import re
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "tools" / "assets" / "genre-atlas.png"
OUTPUT = ROOT / "resources" / "media" / "genres"
FONT = Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf")

# Atlas cells are row-major. Related upstream genre names deliberately share a
# visual language while retaining their own crisp, locally rendered labels.
GENRES = {
    "Action": 0,
    "Superhero": 0,
    "Adventure": 1,
    "Animation": 2,
    "Children": 2,
    "Comedy": 3,
    "Crime": 4,
    "Documentary": 5,
    "Biography": 5,
    "News": 5,
    "Special Interest": 5,
    "Drama": 6,
    "Game Show": 6,
    "Reality": 6,
    "Talk Show": 6,
    "Family": 7,
    "Holiday": 7,
    "Home And Garden": 7,
    "Fantasy": 8,
    "History": 9,
    "Horror": 10,
    "Music": 11,
    "Musical": 11,
    "Mystery": 12,
    "Mini Series": 12,
    "Romance": 13,
    "Soap": 13,
    "Science Fiction": 14,
    "TV Movie": 14,
    "Thriller": 15,
    "Suspense": 15,
    "War": 16,
    "Sporting Event": 16,
    "Western": 17,
    "Anime": 18,
    "Donghua": 18,
    "Short": 19,
    "None": 19,
    "Other": 19,
}


def slug(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_value.casefold()).strip("-") or "other"


def fitted_font(draw: ImageDraw.ImageDraw, label: str, maximum: int) -> ImageFont.FreeTypeFont:
    for size in range(56, 25, -2):
        font = ImageFont.truetype(str(FONT), size)
        if draw.textbbox((0, 0), label, font=font)[2] <= maximum:
            return font
    return ImageFont.truetype(str(FONT), 24)


def main() -> None:
    atlas = Image.open(ATLAS).convert("RGB")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cell_width = atlas.width / 5
    cell_height = atlas.height / 4
    cells = []
    for index in range(20):
        column, row = index % 5, index // 5
        box = (
            round(column * cell_width),
            round(row * cell_height),
            round((column + 1) * cell_width),
            round((row + 1) * cell_height),
        )
        cells.append(ImageOps.fit(atlas.crop(box), (640, 640), method=Image.Resampling.LANCZOS))

    for label, index in GENRES.items():
        tile = cells[index].copy()
        overlay = Image.new("RGBA", tile.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        for y in range(400, 640):
            alpha = int(215 * ((y - 400) / 240) ** 1.4)
            overlay_draw.line((0, y, 640, y), fill=(2, 10, 18, alpha))
        tile = Image.alpha_composite(tile.convert("RGBA"), overlay)
        draw = ImageDraw.Draw(tile)
        font = fitted_font(draw, label.upper(), 560)
        bounds = draw.textbbox((0, 0), label.upper(), font=font, stroke_width=2)
        x = (640 - (bounds[2] - bounds[0])) / 2
        y = 548 - (bounds[3] - bounds[1]) / 2
        draw.text(
            (x, y),
            label.upper(),
            font=font,
            fill=(244, 248, 251, 255),
            stroke_width=2,
            stroke_fill=(1, 9, 17, 230),
        )
        tile.convert("RGB").save(OUTPUT / "{}.jpg".format(slug(label)), quality=91, optimize=True)


if __name__ == "__main__":
    main()
