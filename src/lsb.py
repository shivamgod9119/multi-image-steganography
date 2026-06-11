"""
Low-level Least-Significant-Bit (LSB) embedding and extraction.

Operates on raw RGB image arrays. The higher-level multi-image protocol in
`multi_image.py` decides *what* to embed; this module only knows *how* to
write/read bits into the least significant bit of each colour channel.
"""
from __future__ import annotations

import numpy as np

# Marks the end of an embedded payload inside a single image. Chosen to be a
# byte sequence that effectively never occurs in ordinary UTF-8 text, so the
# decoder can reliably detect where this image's data stops.
DELIMITER = b"~|<END>|~"


def capacity_bytes(img: np.ndarray) -> int:
    """How many payload bytes an image can hold (1 bit per colour channel)."""
    return (img.shape[0] * img.shape[1] * img.shape[2]) // 8


def _bytes_to_bits(data: bytes) -> np.ndarray:
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))


def embed(img: np.ndarray, payload: bytes) -> np.ndarray:
    """
    Return a copy of `img` with `payload` (a DELIMITER is appended automatically)
    written into the LSBs of successive colour-channel values.
    """
    framed = payload + DELIMITER
    bits = _bytes_to_bits(framed)

    flat = img.reshape(-1).copy()
    if bits.size > flat.size:
        raise ValueError(
            f"Payload too large: needs {bits.size} bits but image holds {flat.size}."
        )

    # Clear the LSB of the target channels, then OR in the message bits.
    flat[: bits.size] = (flat[: bits.size] & 0xFE) | bits
    return flat.reshape(img.shape)


def extract(img: np.ndarray) -> bytes:
    """
    Read LSBs from `img` and return the payload that precedes the DELIMITER.
    Raises ValueError if no delimiter is found (image carries no valid payload).
    """
    flat = img.reshape(-1)
    lsbs = (flat & 1).astype(np.uint8)

    # Trim to a whole number of bytes, then pack bits -> bytes.
    usable = lsbs.size - (lsbs.size % 8)
    data = np.packbits(lsbs[:usable]).tobytes()

    idx = data.find(DELIMITER)
    if idx == -1:
        raise ValueError("No delimiter found; image contains no readable payload.")
    return data[:idx]
