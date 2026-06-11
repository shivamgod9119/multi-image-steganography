"""Round-trip and edge-case tests for the multi-image steganography scheme."""
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import decode, encode
from src.codec import MAX_IMAGES, build_fragment, parse_fragment
from src.multi_image import split_message


@pytest.fixture
def covers(tmp_path):
    paths = []
    rng = np.random.default_rng(0)
    for i in range(MAX_IMAGES):
        arr = rng.integers(0, 256, (128, 128, 3), dtype=np.uint8)
        p = tmp_path / f"c{i}.png"
        Image.fromarray(arr, "RGB").save(p)
        paths.append(str(p))
    return paths


def test_roundtrip_recovers_message(covers, tmp_path):
    msg = "Attack at dawn. Coordinates 27.5N 88.4E."
    outs = encode(msg, covers[:5], tmp_path / "out", password="pw")
    assert decode([str(o) for o in outs], password="pw") == msg


def test_unicode_message(covers, tmp_path):
    msg = "नमस्ते — coordinates 🗺️ ahead, 区域 7."
    outs = encode(msg, covers[:3], tmp_path / "out")
    assert decode([str(o) for o in outs]) == msg


def test_wrong_password_rejected(covers, tmp_path):
    outs = encode("secret", covers[:2], tmp_path / "out", password="right")
    with pytest.raises(PermissionError):
        decode([str(o) for o in outs], password="wrong")


def test_image_count_bounds(covers, tmp_path):
    encode("x", covers, tmp_path / "ok")              # 9 images is allowed
    with pytest.raises(ValueError):
        encode("x", covers[:1], tmp_path / "few")     # fewer than 2 -> error
    with pytest.raises(ValueError):
        encode("x", covers + covers[:1], tmp_path / "many")  # 10 -> error


def test_fragment_codec_roundtrip():
    raw = build_fragment(0, b"hello", password="pw")
    seq, text, pwd = parse_fragment(raw)
    assert (seq, text, pwd) == (0, b"hello", "pw")


def test_split_message_even():
    parts = split_message(b"abcdefg", 3)
    assert b"".join(parts) == b"abcdefg"
    assert len(parts) == 3
