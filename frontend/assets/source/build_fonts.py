"""Cut the two typefaces down to what the site uses. Needs fonttools and brotli.

    npm pack @fontsource-variable/manrope @fontsource-variable/newsreader   (unpack both)
    python build_fonts.py FOLDER_WITH_MANROPE_AND_NEWSREADER

Newsreader is fixed at its display size and one weight, which takes each style from about
140 KB to about 21 KB. Both typefaces use the SIL Open Font License, kept beside the files.
"""

import shutil
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

SOURCE, OUT = Path(sys.argv[1]), Path(__file__).parent.parent / "fonts"
LETTERS = [*range(0x20, 0x7F), *range(0xA0, 0x100), 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026]


def cut(source: Path, name: str, letters: list[int], axes: dict[str, int] | None = None) -> None:
    font = TTFont(source)
    if axes:
        font = instantiateVariableFont(font, axes)
    options = subset.Options()
    options.layout_features = ["*"]
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=letters)
    subsetter.subset(font)
    font.flavor = "woff2"
    font.save(OUT / name)


OUT.mkdir(exist_ok=True)
for style in ("normal", "italic"):
    cut(SOURCE / f"newsreader/files/newsreader-latin-opsz-{style}.woff2", f"newsreader-display-{style}.woff2",
        LETTERS, {"opsz": 60, "wght": 340})
    # Both families keep the rupee sign in their extended file, so it ships alone.
    cut(SOURCE / f"newsreader/files/newsreader-latin-ext-opsz-{style}.woff2", f"newsreader-rupee-{style}.woff2",
        [0x20B9], {"opsz": 60, "wght": 340})
cut(SOURCE / "manrope/files/manrope-latin-ext-wght-normal.woff2", "manrope-rupee.woff2", [0x20B9])
shutil.copy(SOURCE / "manrope/files/manrope-latin-wght-normal.woff2", OUT / "manrope.woff2")
