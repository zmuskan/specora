"""Turn the renders into the WebP files the site imports: python pack_images.py RENDER_DIR"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ASSETS = Path(__file__).parent.parent
PUBLIC = ASSETS.parent / "public"


def soften(picture: Image.Image) -> Image.Image:
    """Fade the floor shadow out before the edge, so a wider stage shows no cut. The phone is opaque and stays."""
    pixels = np.asarray(picture.convert("RGBA")).astype(float)
    height, width = pixels.shape[:2]
    x, y = np.arange(width) / width, np.arange(height) / height
    sides = np.clip(np.minimum(x, 1 - x) / 0.2, 0, 1)
    floor = np.clip((1 - y) / 0.09, 0, 1)
    fade = (sides * sides * (3 - 2 * sides))[None, :] * (floor * floor * (3 - 2 * floor))[:, None]
    alpha = pixels[..., 3]
    pixels[..., 3] = np.where(alpha > 250, alpha, alpha * fade)
    return Image.fromarray(pixels.round().astype("uint8"))


for source in sorted(Path(sys.argv[1]).glob("[a-z]*.png")):
    scene = source.stem in {"hero", "studio", "trio"}
    target = (ASSETS / "scenes" if scene else PUBLIC / "devices") / f"{source.stem}.webp"
    target.parent.mkdir(parents=True, exist_ok=True)
    image = Image.open(source)
    if not scene and not source.stem.endswith("-detail"):
        image = soften(image)
    image.save(target, quality=88 if scene else 90, method=6)
    print(target.name, target.stat().st_size // 1024, "KB")
