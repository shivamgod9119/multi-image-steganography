"""
Per-image payload framing.

Each cover image carries one *fragment* of the full secret message. A fragment
is framed as:

    MAGIC (3 bytes) | SEQ (1 ASCII digit) | [PWD:<password>; on fragment 0] | text

The MAGIC tag lets the decoder confirm an image actually holds our data, and the
single-digit SEQ tells it where this fragment belongs when reassembling.

  >>> Design note (the 9-image limit) <<<
The sequence number is a SINGLE ASCII digit ('0'..'8'). That is a deliberate,
documented constraint from the original design: a two-digit index like "10"
would be ambiguous during decoding — the reader could not tell whether "10" is
fragment index ten or simply the characters '1','0' belonging to the password or
the message body. Keeping the index to one digit removes that ambiguity, which
caps the scheme at 9 cover images. See README for how this could be extended.
"""
from __future__ import annotations

MAGIC = b"ST9"
MAX_IMAGES = 9


def build_fragment(seq: int, text: bytes, password: str | None) -> bytes:
    """Frame one message fragment for embedding into a single image."""
    if not (0 <= seq < MAX_IMAGES):
        raise ValueError(f"seq must be 0..{MAX_IMAGES - 1}, got {seq}")
    seq_byte = str(seq).encode("ascii")  # single digit
    header = b""
    if seq == 0 and password:
        header = b"PWD:" + password.encode("utf-8") + b";"
    return MAGIC + seq_byte + header + text


def parse_fragment(raw: bytes):
    """
    Inverse of build_fragment.
    Returns (seq:int, text:bytes, password:str|None).
    `raw` is the payload extracted from one image (delimiter already stripped).
    """
    if not raw.startswith(MAGIC):
        raise ValueError("Image does not carry a valid ST9 payload (bad magic).")
    body = raw[len(MAGIC):]
    seq = int(chr(body[0]))
    body = body[1:]

    password = None
    if body.startswith(b"PWD:"):
        end = body.index(b";")
        password = body[4:end].decode("utf-8")
        body = body[end + 1:]
    return seq, body, password
