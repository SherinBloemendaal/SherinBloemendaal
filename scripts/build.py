#!/usr/bin/env python3
"""Writes the images the profile README shows.

1. name-light.svg and name-dark.svg: the name in IBM Plex Mono and the tagline in IBM Plex Sans, the
   typefaces of sherin.dev, outlined to paths. GitHub shows README images as images, which load no
   fonts, so the letters have to be shapes. The name is typed letter by letter when the image loads,
   like the prompt on the site, and the cursor then blinks a few times and stays. Without animation
   (or with "reduce motion" on) the image is the finished frame.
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

# The colours of sherin.dev (--fg, --muted and --accent) for each theme.
THEMES = {
    "light": {"name": "#18181a", "tagline": "#5a5a57", "cursor": "#0a7a55"},
    "dark": {"name": "#e8e8e4", "tagline": "#a0a09a", "cursor": "#5fd3a1"},
}

# The typing, in seconds.
TYPE_START = 0.4  # the empty line with its cursor, before the first letter
TYPE_STEP = 0.07  # per character
BLINK = 1.0  # one blink of the cursor
BLINKS = 3  # after the last letter; then the cursor stays
CURSOR_GAP, CURSOR_WIDTH = 5, 10  # the block cursor after the name

# Icons drawn on the macOS grid keep a margin around the shape. The others fill their canvas, so they
# are scaled to the same share of it, otherwise they would look larger in the row.
FULL_BLEED = {"eb-mcp", "shellops", "webra"}
MAC_SHAPE_SHARE = 824 / 1024


def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def outline(text, font, px, tracking=0.0):
    """Sets `text` from x = 0 on baseline y = 0. Returns one (path, x where the character ends) for
    each character, with the width and the ink bounds of the whole text."""
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    scale = px / font["head"].unitsPerEm
    bounds = BoundsPen(glyphs)
    chars = []
    x = 0.0
    for char in text:
        glyph = glyphs[cmap[ord(char)]]
        transform = (scale, 0, 0, -scale, x, 0)
        pen = SVGPathPen(glyphs, ntos=number)
        glyph.draw(TransformPen(pen, transform))
        glyph.draw(TransformPen(bounds, transform))
        x += glyph.width * scale
        chars.append((pen.getCommands(), x))
        x += tracking * px
    return chars, x - tracking * px, bounds.bounds


def write_name(fonts):
    mono = TTFont(fonts / "ibm-plex-mono-600.woff2")
    sans = instantiateVariableFont(TTFont(fonts / "ibm-plex-sans.woff2"), {"wght": 400})

    name, name_width, name_bounds = outline(NAME, mono, NAME_PX, NAME_TRACKING)
    tagline, tagline_width, tagline_bounds = outline(TAGLINE, sans, TAGLINE_PX)
    if max(name_width + 2 * (CURSOR_GAP + CURSOR_WIDTH), tagline_width) > WIDTH:
        sys.exit("The name or the tagline is wider than the image.")

    name_y = PAD_TOP - name_bounds[1]  # the top of the ink sits on PAD_TOP
    tagline_y = name_y + GAP
    height = round(tagline_y + tagline_bounds[3] + PAD_BOTTOM)
    label = f"{NAME}. {TAGLINE}."

    # The cursor stands after the last typed character. Each keyframe holds until the next one
    # (step-end), so the cursor jumps as a letter appears.
    typed = TYPE_STEP * len(name)
    cursor_at = [0.0] + [end + CURSOR_GAP for _, end in name]
    moves = "\n".join(
        f"  {number(100 * i / len(name))}% {{ transform: translateX({number(x)}px); }}"
        for i, x in enumerate(cursor_at)
    )
    letters = "\n".join(
        f'<path style="animation-delay: {number(TYPE_START + TYPE_STEP * (i + 1))}s" d="{path}"/>'
        for i, (path, _) in enumerate(name)
        if path  # a space draws nothing
    )
    cursor_top = name_bounds[1] - 5
    cursor_height = 8 - cursor_top

    for theme, colour in THEMES.items():
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-label="{label}">
<style>
/* Everything here only describes the way in: with no animation the image is the finished frame. */
@keyframes appear {{ from {{ opacity: 0; }} }}
@keyframes move {{
{moves}
}}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
.name path {{ animation: appear 1ms both; }}
.cursor {{
  transform: translateX({number(cursor_at[-1])}px);
  animation:
    move {number(typed)}s step-end {number(TYPE_START)}s both,
    blink {number(BLINK)}s step-end {number(TYPE_START + typed)}s {BLINKS};
}}
.tagline {{ animation: appear 500ms ease-out {number(TYPE_START + typed + 0.15)}s both; }}
@media (prefers-reduced-motion: reduce) {{
  .name path, .cursor, .tagline {{ animation: none; }}
}}
</style>
<g transform="translate({number((WIDTH - name_width) / 2)} {number(name_y)})">
<g class="name" fill="{colour["name"]}">
{letters}
</g>
<rect class="cursor" y="{number(cursor_top)}" width="{CURSOR_WIDTH}" height="{number(cursor_height)}" fill="{colour["cursor"]}"/>
</g>
<path class="tagline" fill="{colour["tagline"]}" transform="translate({number((WIDTH - tagline_width) / 2)} {number(tagline_y)})" d="{"".join(path for path, _ in tagline)}"/>
</svg>
"""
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
