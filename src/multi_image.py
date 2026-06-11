"""
Multi-image steganography — the core idea.

Instead of hiding an entire secret message inside one cover image (which
concentrates all the LSB changes in a single histogram and is easier to detect),
the message is split into fragments and spread across up to 9 cover images. Each
image therefore absorbs only a small share of the edits, keeping every
individual image's histogram close to its original and harder to flag with
statistical steganalysis.

Public API:
    encode(message, cover_paths, out_dir, password=None) -> list[Path]
    decode(stego_paths, password=None) -> str
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .codec import MAX_IMAGES, build_fragment, parse_fragment
from .lsb import capacity_bytes, embed, extract


def _load(path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB"), dtype=np.uint8)


def _save(arr: np.ndarray, path) -> None:
    Image.fromarray(arr, mode="RGB").save(path)  # PNG: lossless, preserves LSBs


def split_message(data: bytes, n: int) -> list[bytes]:
    """Split bytes into n nearly equal contiguous fragments."""
    size = len(data)
    step = -(-size // n)  # ceil division
    parts = [data[i:i + step] for i in range(0, size, step)]
    while len(parts) < n:           # pad with empty fragments if message is short
        parts.append(b"")
    return parts[:n]


def encode(message: str, cover_paths: list[str], out_dir: str,
           password: str | None = None) -> list[Path]:
    n = len(cover_paths)
    if not (2 <= n <= MAX_IMAGES):
        raise ValueError(f"Use between 2 and {MAX_IMAGES} cover images (got {n}).")

    fragments = split_message(message.encode("utf-8"), n)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    outputs = []
    for i, (frag, cover) in enumerate(zip(fragments, cover_paths)):
        img = _load(cover)
        payload = build_fragment(i, frag, password)
        if len(payload) + 16 > capacity_bytes(img):
            raise ValueError(f"Cover image {cover} is too small for its fragment.")
        stego = embed(img, payload)
        out_path = out_dir / f"{Path(cover).stem}_stego.png"
        _save(stego, out_path)
        outputs.append(out_path)
    return outputs


def decode(stego_paths: list[str], password: str | None = None) -> str:
    fragments: dict[int, bytes] = {}
    stored_password = None

    for path in stego_paths:
        raw = extract(_load(path))
        seq, text, pwd = parse_fragment(raw)
        if pwd is not None:
            stored_password = pwd
        fragments[seq] = text

    if stored_password is not None and password != stored_password:
        raise PermissionError("Incorrect password — refusing to reassemble message.")

    ordered = b"".join(fragments[k] for k in sorted(fragments))
    return ordered.decode("utf-8")
