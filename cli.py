"""
Command-line interface for multi-image steganography.

Examples
--------
Hide a message across several cover images:

    python cli.py encode \
        --message "meet at the old library at noon" \
        --covers covers/cover_1.png covers/cover_2.png covers/cover_3.png \
        --out out/ --password swordfish

Recover it from the stego images:

    python cli.py decode \
        --images out/cover_1_stego.png out/cover_2_stego.png out/cover_3_stego.png \
        --password swordfish
"""
from __future__ import annotations

import argparse
import sys

from src import decode, encode


def main(argv=None):
    p = argparse.ArgumentParser(description="Multi-image LSB steganography (up to 9 images).")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("encode", help="Hide a message across cover images.")
    g = e.add_mutually_exclusive_group(required=True)
    g.add_argument("--message", help="Secret message text.")
    g.add_argument("--message-file", help="Path to a text file with the secret message.")
    e.add_argument("--covers", nargs="+", required=True, help="2-9 cover image paths.")
    e.add_argument("--out", default="out", help="Output directory for stego images.")
    e.add_argument("--password", default=None, help="Optional password for retrieval.")

    d = sub.add_parser("decode", help="Recover a message from stego images.")
    d.add_argument("--images", nargs="+", required=True, help="Stego image paths.")
    d.add_argument("--password", default=None, help="Password, if one was set.")

    args = p.parse_args(argv)

    if args.cmd == "encode":
        message = args.message
        if args.message_file:
            with open(args.message_file, encoding="utf-8") as fh:
                message = fh.read()
        outs = encode(message, args.covers, args.out, password=args.password)
        print(f"Hid message across {len(outs)} image(s):")
        for o in outs:
            print(f"  {o}")

    elif args.cmd == "decode":
        try:
            msg = decode(args.images, password=args.password)
        except PermissionError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        print("Recovered message:")
        print(msg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
