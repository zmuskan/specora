"""Turn the cinema renders into the files the home page uses: python pack_cinema.py RENDER_DIR"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SOURCE = Path(sys.argv[1])
ASSETS = Path(__file__).parent.parent / "cinema"
PUBLIC = ASSETS.parent.parent / "public" / "cinema"
FLOOR = {"wide": (0.80, 0.86), "tall": (0.86, 0.915)}  # where the floor in front of the chair takes over from the wall


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def cut_out(name: str, shape: str) -> Image.Image:
    """The chair with the floor it is reflected in, so lettering can sit between it and the wall."""
    picture = np.asarray(Image.open(SOURCE / f"{name}.png").convert("RGB"))
    chair = np.asarray(Image.open(SOURCE / f"{name}-mask.png"))[..., 3] / 255
    height, width = chair.shape
    y = (np.arange(height) / height)[:, None]
    x = (np.arange(width) / width)[None, :]
    start, end = FLOOR[shape]
    floor = smooth((y - start) / (end - start)) * smooth(np.minimum(x, 1 - x) / 0.12)
    alpha = np.maximum(chair, floor)
    return Image.fromarray(np.dstack([picture, (alpha * 255).round()]).astype("uint8"), "RGBA")


def save(image: Image.Image, path: Path, quality: int) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, quality=quality, method=6)
    return path.stat().st_size


total = 0
for shape in ("wide", "tall"):
    save(Image.open(SOURCE / f"{shape}-plate.png"), ASSETS / f"{shape}-plate.webp", 90)
    save(cut_out(f"{shape}-move-00", shape), ASSETS / f"{shape}-subject.webp", 92)
    for frame in sorted(SOURCE.glob(f"{shape}-move-??.png")):
        total += save(Image.open(frame), PUBLIC / shape / f"{frame.stem[-7:]}.webp", 90)
for frame in sorted(SOURCE.glob("wide-tilt-??.png")):
    total += save(cut_out(frame.stem, "wide"), PUBLIC / "wide" / f"{frame.stem[-7:]}.webp", 90)
paths = {shape: json.loads((SOURCE / f"{shape}.json").read_text()) for shape in ("wide", "tall")}
(ASSETS / "path.json").write_text(json.dumps(paths, separators=(",", ":")) + "\n")
print(total // 1024, "KB of frames")
