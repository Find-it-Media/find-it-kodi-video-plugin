"""Build labelled Kodi navigation tiles from the generated Find It atlas."""

import re
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "tools" / "assets" / "navigation-atlas.png"
OUTPUT = ROOT / "resources" / "media" / "navigation"
FONT = Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf")
LABELS = (
    "Discover", "Movies", "TV Shows", "Anime",
    "Search", "Lists", "Genres", "Years",
    "Languages", "Providers", "Favourites", "Recently Viewed",
    "Search History", "Diagnostics", "Settings", "Smart Picks",
)


def slug(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_value.casefold()).strip("-")


def fitted_font(draw: ImageDraw.ImageDraw, label: str) -> ImageFont.FreeTypeFont:
    for size in range(54, 23, -2):
        font = ImageFont.truetype(str(FONT), size)
        if draw.textbbox((0, 0), label, font=font)[2] <= 560:
            return font
    return ImageFont.truetype(str(FONT), 22)


def main() -> None:
    atlas = Image.open(ATLAS).convert("RGB")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cell_width, cell_height = atlas.width / 4, atlas.height / 4
    for index, label in enumerate(LABELS):
        column, row = index % 4, index // 4
        box = (
            round(column * cell_width), round(row * cell_height),
            round((column + 1) * cell_width), round((row + 1) * cell_height),
        )
        tile = ImageOps.fit(atlas.crop(box), (640, 640), method=Image.Resampling.LANCZOS)
        overlay = Image.new("RGBA", tile.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        for y in range(400, 640):
            alpha = int(215 * ((y - 400) / 240) ** 1.4)
            overlay_draw.line((0, y, 640, y), fill=(2, 10, 18, alpha))
        tile = Image.alpha_composite(tile.convert("RGBA"), overlay)
        draw = ImageDraw.Draw(tile)
        value = label.upper()
        font = fitted_font(draw, value)
        bounds = draw.textbbox((0, 0), value, font=font, stroke_width=2)
        x = (640 - (bounds[2] - bounds[0])) / 2
        y = 548 - (bounds[3] - bounds[1]) / 2
        draw.text(
            (x, y), value, font=font, fill=(244, 248, 251, 255),
            stroke_width=2, stroke_fill=(1, 9, 17, 230),
        )
        tile.convert("RGB").save(OUTPUT / "{}.jpg".format(slug(label)), quality=91, optimize=True)


if __name__ == "__main__":
    main()
