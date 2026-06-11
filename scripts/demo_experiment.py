"""
Demonstration: why spreading a message across many images is harder to detect.

We embed the SAME long message two ways and compare per-image distortion:

  (A) Concentrated  - the entire message hidden in a single cover image.
  (B) Spread        - the message split across 9 cover images (this project's idea).

For each stego image we report PSNR, number of LSBs changed, and a histogram
chi-square distance from its cover. Spreading the payload means each image
absorbs far fewer edits, so every image stays closer to its original histogram —
exactly the property that makes the hidden data hard to flag statistically.

Outputs a summary table and reports/histogram_comparison.png.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.codec import build_fragment
from src.lsb import embed
from src.metrics import bits_changed, histogram_distance, psnr
from src.multi_image import split_message

ROOT = Path(__file__).resolve().parent.parent
COVERS = ROOT / "covers"
REPORTS = ROOT / "reports"

MESSAGE = (
    "In cryptography the content of a message is scrambled, but the fact that a "
    "secret exists is obvious. Steganography hides the very existence of the "
    "message. By distributing the payload across nine separate carrier images, "
    "no single image carries enough change to raise a statistical alarm, which "
    "is the core contribution of this project. " * 6
)


def _load(p):
    return np.array(Image.open(p).convert("RGB"), dtype=np.uint8)


def main():
    REPORTS.mkdir(exist_ok=True)
    data = MESSAGE.encode("utf-8")
    covers = [_load(COVERS / f"cover_{i+1}.png") for i in range(9)]

    # (A) Concentrated: whole message in cover_1
    conc_payload = build_fragment(0, data, password=None)
    conc_stego = embed(covers[0], conc_payload)
    conc = {
        "bits": bits_changed(covers[0], conc_stego),
        "psnr": psnr(covers[0], conc_stego),
        "hdist": histogram_distance(covers[0], conc_stego),
    }

    # (B) Spread: message split across all 9 covers
    frags = split_message(data, 9)
    spread_rows = []
    spread_stegos = []
    for i, (frag, cov) in enumerate(zip(frags, covers)):
        st = embed(cov, build_fragment(i, frag, password=None))
        spread_stegos.append(st)
        spread_rows.append({
            "bits": bits_changed(cov, st),
            "psnr": psnr(cov, st),
            "hdist": histogram_distance(cov, st),
        })
    spread_avg = {k: float(np.mean([r[k] for r in spread_rows])) for k in ("bits", "psnr", "hdist")}

    # ---- print table ----
    print(f"Message size: {len(data)} bytes\n")
    print(f"{'Scheme':<28}{'LSBs changed':>14}{'PSNR (dB)':>12}{'Hist L1 dist':>14}")
    print("-" * 68)
    print(f"{'Concentrated (1 image)':<28}{conc['bits']:>14,}{conc['psnr']:>12.2f}{conc['hdist']:>14.2f}")
    print(f"{'Spread (per image, avg of 9)':<28}{spread_avg['bits']:>14,.0f}{spread_avg['psnr']:>12.2f}{spread_avg['hdist']:>14.2f}")
    print("-" * 68)
    print(f"Per-image edits reduced ~{conc['bits'] / max(spread_avg['bits'], 1):.1f}x; "
          f"histogram shift reduced ~{conc['hdist'] / max(spread_avg['hdist'], 1e-9):.1f}x.")

    # ---- histogram plot (red channel) ----
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    bins = np.arange(257)

    axes[0].hist(covers[0][..., 0].ravel(), bins=bins, alpha=0.6, label="cover")
    axes[0].hist(conc_stego[..., 0].ravel(), bins=bins, alpha=0.6, label="stego")
    axes[0].set_title(f"Concentrated: 1 image\nL1={conc['hdist']:.0f}, PSNR={conc['psnr']:.1f} dB")
    axes[0].legend(); axes[0].set_xlabel("Red value")

    axes[1].hist(covers[0][..., 0].ravel(), bins=bins, alpha=0.6, label="cover")
    axes[1].hist(spread_stegos[0][..., 0].ravel(), bins=bins, alpha=0.6, label="stego")
    axes[1].set_title(f"Spread: 1 of 9 images\nL1={spread_rows[0]['hdist']:.0f}, "
                      f"PSNR={spread_rows[0]['psnr']:.1f} dB")
    axes[1].legend(); axes[1].set_xlabel("Red value")

    fig.suptitle("Cover vs stego histograms — spreading keeps each image closer to its original")
    fig.tight_layout()
    fig.savefig(REPORTS / "histogram_comparison.png", dpi=120)
    print(f"\nSaved plot -> {REPORTS / 'histogram_comparison.png'}")

    return conc, spread_avg


if __name__ == "__main__":
    main()
