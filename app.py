"""
Streamlit demo for multi-image steganography.

Run:
    streamlit run app.py

Lets you type a message, pick how many cover images to spread it across, hide it,
preview the stego images, and decode it back — with live PSNR / histogram-shift
metrics showing how little each image changed.
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image

from src.codec import build_fragment
from src.lsb import embed, extract
from src.metrics import bits_changed, histogram_distance, psnr
from src.multi_image import split_message
from src.codec import parse_fragment

COVERS = Path(__file__).resolve().parent / "covers"

st.set_page_config(page_title="Multi-Image Steganography", layout="wide")
st.title("Multi-Image Steganography")
st.caption("Hide a message across up to 9 images so no single histogram reveals it.")

cover_files = sorted(COVERS.glob("cover_*.png"))
if not cover_files:
    st.error("No sample covers found. Run: python scripts/make_sample_covers.py")
    st.stop()

msg = st.text_area("Secret message", "Meet at the north pier at 0300. Tell no one.")
n = st.slider("Number of cover images to spread across", 2, min(9, len(cover_files)), 5)
password = st.text_input("Password (optional)", type="password")

if st.button("Hide message"):
    covers = [np.array(Image.open(p).convert("RGB"), dtype=np.uint8) for p in cover_files[:n]]
    frags = split_message(msg.encode("utf-8"), n)
    stegos, rows = [], []
    for i, (frag, cov) in enumerate(zip(frags, covers)):
        st_img = embed(cov, build_fragment(i, frag, password or None))
        stegos.append(st_img)
        rows.append((f"image {i+1}", bits_changed(cov, st_img),
                     round(psnr(cov, st_img), 1), round(histogram_distance(cov, st_img), 0)))

    st.subheader("Stego images")
    cols = st.columns(min(n, 5))
    for i, img in enumerate(stegos):
        cols[i % len(cols)].image(img, caption=f"image {i+1}", use_container_width=True)

    st.subheader("Per-image distortion")
    st.table({"image": [r[0] for r in rows],
              "LSBs changed": [r[1] for r in rows],
              "PSNR (dB)": [r[2] for r in rows],
              "histogram shift": [r[3] for r in rows]})

    # decode back as a sanity check
    recovered = b"".join(
        parse_fragment(extract(s))[1] for s in sorted(stegos, key=lambda s: parse_fragment(extract(s))[0])
    ).decode("utf-8")
    st.success(f"Decoded back: {recovered}")
