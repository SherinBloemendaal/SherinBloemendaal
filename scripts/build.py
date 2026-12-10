#!/usr/bin/env python3
"""Writes the images the profile README shows.

1. name-light.svg and name-dark.svg: the name in IBM Plex Mono and the tagline in IBM Plex Sans, the
   typefaces of sherin.dev, outlined to paths. GitHub serves README images through a proxy that loads
   no fonts, so the letters have to be shapes.
2. icons/<app>.png (32 px) and icons/<app>@2x.png (64 px) from the drawings in art/.

    pip install fonttools brotli        # brotli reads the .woff2 files
    brew install librsvg                # rsvg-convert draws the icons
    python3 scripts/build.py [path to the fonts folder of sherin.dev]

The fonts folder defaults to ../sherin.dev/site/assets/fonts, a checkout of the site next to this one.
"""

import subprocess
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent

NAME = "Sherin Bloemendaal"
TAGLINE = "Small tools I build: Mac apps, command-line tools and desktop apps"

WIDTH = 620  # the README shows the image at this width
NAME_PX = 44
NAME_TRACKING = -0.02  # in em, as the headings on the site
TAGLINE_PX = 17
GAP = 36  # from the baseline of the name to the baseline of the tagline
PAD_TOP, PAD_BOTTOM = 26, 24

# The text colours of sherin.dev (--fg and --muted) for each theme.
THEMES = {
    "light": {"name": "#18181a", "tagline": "#5a5a57"},
    "dark": {"name": "#e8e8e4", "tagline": "#a0a09a"},
}

# Icons drawn on the macOS grid keep a margin around the shape. The others fill their canvas, so they
# are scaled to the same share of it, otherwise they would look larger in the row.
FULL_BLEED = {"eb-mcp", "shellops", "webra"}
MAC_SHAPE_SHARE = 824 / 1024


def outline(text, font, px, tracking=0.0):
    """Returns the path of `text` set from x = 0 on baseline y = 0, with its width and ink bounds."""
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    scale = px / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=lambda value: f"{value:.2f}".rstrip("0").rstrip("."))
    bounds = BoundsPen(glyphs)
    x = 0.0
    for char in text:
        glyph = glyphs[cmap[ord(char)]]
        transform = (scale, 0, 0, -scale, x, 0)
        glyph.draw(TransformPen(pen, transform))
        glyph.draw(TransformPen(bounds, transform))
        x += glyph.width * scale + tracking * px
    return pen.getCommands(), x - tracking * px, bounds.bounds


def write_name(fonts):
    mono = TTFont(fonts / "ibm-plex-mono-600.woff2")
    sans = instantiateVariableFont(TTFont(fonts / "ibm-plex-sans.woff2"), {"wght": 400})

    name_path, name_width, name_bounds = outline(NAME, mono, NAME_PX, NAME_TRACKING)
    tagline_path, tagline_width, tagline_bounds = outline(TAGLINE, sans, TAGLINE_PX)
    if max(name_width, tagline_width) > WIDTH:
        sys.exit("The name or the tagline is wider than the image.")

    name_y = PAD_TOP - name_bounds[1]  # the top of the ink sits on PAD_TOP
    tagline_y = name_y + GAP
    height = round(tagline_y + tagline_bounds[3] + PAD_BOTTOM)
    label = f"{NAME}. {TAGLINE}."

    for theme, colour in THEMES.items():
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
            f'viewBox="0 0 {WIDTH} {height}" role="img" aria-label="{label}">\n'
            f'<path fill="{colour["name"]}" transform="translate({(WIDTH - name_width) / 2:.2f} {name_y:.2f})" '
            f'd="{name_path}"/>\n'
            f'<path fill="{colour["tagline"]}" '
            f'transform="translate({(WIDTH - tagline_width) / 2:.2f} {tagline_y:.2f})" d="{tagline_path}"/>\n'
            "</svg>\n"
        )
        (ROOT / f"name-{theme}.svg").write_text(svg)


def write_icons():
    out = ROOT / "icons"
    out.mkdir(exist_ok=True)
    for art in sorted((ROOT / "art").glob("*.svg")):
        zoom = MAC_SHAPE_SHARE if art.stem in FULL_BLEED else 1
        for size, suffix in ((32, ""), (64, "@2x")):
            subprocess.run(
                [
                    "rsvg-convert",
                    "--keep-aspect-ratio",
                    "--width", str(round(size * zoom)),
                    "--page-width", str(size),
                    "--page-height", str(size),
                    "--left", f"{size * (1 - zoom) / 2:.2f}",
                    "--top", f"{size * (1 - zoom) / 2:.2f}",
                    "--output", str(out / f"{art.stem}{suffix}.png"),
                    str(art),
                ],
                check=True,
            )


if __name__ == "__main__":
    fonts = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "sherin.dev" / "site" / "assets" / "fonts"
    write_name(fonts)
    write_icons()
