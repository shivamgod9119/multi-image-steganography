"""Image-quality and detectability metrics used to evaluate the stego output."""
from __future__ import annotations

import numpy as np


def psnr(original: np.ndarray, stego: np.ndarray) -> float:
    """Peak Signal-to-Noise Ratio (dB). Higher = stego closer to the original."""
    mse = np.mean((original.astype(np.float64) - stego.astype(np.float64)) ** 2)
    if mse == 0:
        return float("inf")
    return 10 * np.log10((255.0 ** 2) / mse)


def histogram_distance(original: np.ndarray, stego: np.ndarray) -> float:
    """
    Total L1 distance between the per-channel 0-255 histograms of the cover and
    stego images (sum of absolute bin-count differences over all channels).

    It directly measures how much the pixel-value distribution shifted: lower
    means the stego histogram barely moved from the cover, which is precisely the
    property histogram-based steganalysis looks for. Robust to empty bins, unlike
    a chi-square with a tiny denominator.
    """
    total = 0.0
    for c in range(3):
        h_o = np.bincount(original[..., c].ravel(), minlength=256).astype(np.float64)
        h_s = np.bincount(stego[..., c].ravel(), minlength=256).astype(np.float64)
        total += np.sum(np.abs(h_s - h_o))
    return float(total)


def bits_changed(original: np.ndarray, stego: np.ndarray) -> int:
    """Number of channel values whose LSB was flipped by embedding."""
    return int(np.sum(original != stego))
