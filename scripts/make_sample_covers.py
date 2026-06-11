"""
Generate 9 synthetic-but-natural-looking cover images so the project is
self-contained and the demo runs without any external downloads.

Each image combines smooth low-frequency gradients with fine noise, giving
photo-like, non-trivial colour histograms (rather than flat synthetic blocks).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

COVERS = Path(__file__).resolve().parent.parent / "covers"
SIZE = 512


def smooth_field(rng, size, scale):
    """Upsample low-res noise into a smooth gradient field in [0, 1]."""
    low = rng.random((scale, scale))
    img = Image.fromarray((low * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
    a = np.asarray(img, dtype=np.float64) / 255.0
    return (a - a.min()) / (a.ptp() + 1e-9)


def make_cover(seed: int, size: int = SIZE) -> np.ndarray:
    rng = np.random.default_rng(seed)
    channels = []
    for _ in range(3):
        base = smooth_field(rng, size, scale=rng.integers(6, 16))     # broad gradient
        texture = smooth_field(rng, size, scale=rng.integers(40, 90)) # finer texture
        grain = rng.normal(0, 0.03, (size, size))                     # subtle grain
        ch = 0.55 * base + 0.4 * texture + grain
        ch = np.clip(ch, 0, 1)
        channels.append((ch * 255).astype(np.uint8))
    return np.stack(channels, axis=-1)


def main():
    COVERS.mkdir(exist_ok=True)
    for i in range(9):
        arr = make_cover(seed=100 + i)
        Image.fromarray(arr, "RGB").save(COVERS / f"cover_{i+1}.png")
    print(f"Wrote 9 cover images to {COVERS}/")


if __name__ == "__main__":
    main()
