"""Build deterministic navigation tiles in the Find It skin visual language."""

import re
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
BACKGROUND = ROOT / "tools" / "assets" / "findit-obsidian-crimson.png"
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
    for size in range(52, 23, -2):
        font = ImageFont.truetype(str(FONT), size)
        if draw.textbbox((0, 0), label, font=font)[2] <= 540:
            return font
    return ImageFont.truetype(str(FONT), 22)


def draw_glyph(draw: ImageDraw.ImageDraw, index: int) -> None:
    """Draw a simple original line glyph; variation stays deterministic."""
    red, white = (229, 9, 20, 255), (246, 246, 247, 255)
    kind = index % 8
    if kind == 0:  # compass/discover
        draw.ellipse((220, 120, 420, 320), outline=red, width=18)
        draw.polygon(((340, 158), (310, 256), (280, 286), (312, 188)), fill=white)
    elif kind == 1:  # media/play
        draw.rounded_rectangle((212, 130, 428, 310), radius=24, outline=white, width=16)
        draw.polygon(((298, 174), (298, 268), (374, 221)), fill=red)
    elif kind == 2:  # stacked screens
        draw.rounded_rectangle((190, 145, 398, 290), radius=18, outline=white, width=15)
        draw.rounded_rectangle((246, 106, 450, 250), radius=18, outline=red, width=15)
    elif kind == 3:  # star
        draw.regular_polygon((320, 216, 112), n_sides=5, rotation=-90, outline=red, width=17)
    elif kind == 4:  # search
        draw.ellipse((205, 110, 390, 295), outline=white, width=18)
        draw.line((365, 270, 452, 356), fill=red, width=24)
    elif kind == 5:  # list
        for y in (140, 210, 280):
            draw.rounded_rectangle((206, y, 238, y + 32), radius=6, fill=red)
            draw.line((270, y + 16, 434, y + 16), fill=white, width=14)
    elif kind == 6:  # grid
        for x in (218, 326):
            for y in (128, 236):
                draw.rounded_rectangle((x, y, x + 88, y + 88), radius=14, outline=red if x == y - 18 else white, width=13)
    else:  # sliders/settings
        for y, x in ((140, 286), (210, 368), (280, 250)):
            draw.line((202, y, 438, y), fill=white, width=12)
            draw.ellipse((x - 18, y - 18, x + 18, y + 18), fill=red)


def tile_for(label: str, index: int, background: Image.Image) -> Image.Image:
    tile = ImageOps.fit(background, (640, 640), method=Image.Resampling.LANCZOS).convert("RGBA")
    shade = Image.new("RGBA", tile.size, (5, 6, 8, 72))
    tile = Image.alpha_composite(tile, shade)
    draw = ImageDraw.Draw(tile)
    draw_glyph(draw, index)
    draw.rounded_rectangle((40, 420, 600, 594), radius=22, fill=(8, 9, 11, 232))
    draw.rectangle((64, 420, 576, 425), fill=(229, 9, 20, 255))
    value = label.upper()
    font = fitted_font(draw, value)
    bounds = draw.textbbox((0, 0), value, font=font)
    x = (640 - (bounds[2] - bounds[0])) / 2
    y = 505 - (bounds[3] - bounds[1]) / 2
    draw.text((x, y), value, font=font, fill=(246, 246, 247, 255))
    return tile.convert("RGB")


def main() -> None:
    background = Image.open(BACKGROUND).convert("RGB")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for index, label in enumerate(LABELS):
        tile_for(label, index, background).save(
            OUTPUT / "{}.jpg".format(slug(label)), quality=92, optimize=True
        )


if __name__ == "__main__":
    main()
