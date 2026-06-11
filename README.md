# Multi-Image Steganography

Hide a secret text message by **spreading it across multiple cover images** (up to 9)
instead of stuffing it all into one. Because each image then absorbs only a small
share of the changes, no single image's histogram shows a tell-tale spike — making
the hidden data substantially harder to detect with statistical steganalysis than
ordinary single-image LSB steganography.

> Steganography hides the *existence* of a message (unlike cryptography, which only
> hides its *contents*). The weakness of naive LSB steganography is that cramming a
> long message into one image visibly distorts that image's pixel-value histogram.
> This project's contribution is to distribute the payload so that distortion is
> divided across many carriers.

---

## The idea

1. The message is split into *N* fragments (N = number of cover images, 2–9).
2. Each fragment is embedded into a different cover image using LSB encoding.
3. Each image stores a tiny header — a `ST9` magic tag, a **single-digit sequence
   number**, and (on the first image) an optional password — followed by its
   fragment and an end delimiter.
4. To recover the message, all stego images are read, fragments are reordered by
   their sequence number, the password is verified, and the original message is
   reassembled.

### Why a maximum of 9 images

The per-image sequence number is a **single ASCII digit** (`0`–`8`). This is a
deliberate design choice: a two-digit index such as `10` would be ambiguous at
decode time — the reader could not tell whether `10` means "fragment ten" or is
simply the digits `1` and `0` belonging to the password or the message body.
Restricting the index to one digit removes that ambiguity at the cost of capping
the scheme at 9 carriers. (A future version could lift this by length-prefixing the
index or reserving an escape byte — see *Limitations*.)

---

## Results

Hiding the **same 2,022-byte message** two ways, measured on the included
512×512 cover images:

| Scheme                          | LSBs changed (per image) | PSNR (dB) | Histogram shift (L1) |
| ------------------------------- | -----------------------: | --------: | -------------------: |
| Concentrated — all in 1 image   |                    8,226 |     67.9  |                2,940 |
| **Spread — across 9 images**    |                **958**   |  **77.3** |              **832** |

Spreading the payload cuts the edits each image carries by about **8.6×**, raises
per-image PSNR by roughly **9 dB**, and reduces each image's histogram shift by
about **3.5×** — i.e. every carrier stays much closer to its original, which is
exactly what defeats histogram-based detectors.

![Histogram comparison](reports/histogram_comparison.png)

*Left:* a single image carrying the whole message deviates more from its cover.
*Right:* one of nine images carrying a fragment is far closer to its cover.

---

## Quickstart

```bash
pip install -r requirements.txt
python scripts/make_sample_covers.py     # generates 9 sample cover images
```

**Hide a message** across three images, protected by a password:

```bash
python cli.py encode \
  --message "meet at the old library at noon" \
  --covers covers/cover_1.png covers/cover_2.png covers/cover_3.png \
  --out out/ --password swordfish
```

**Recover it** from the stego images:

```bash
python cli.py decode \
  --images out/cover_1_stego.png out/cover_2_stego.png out/cover_3_stego.png \
  --password swordfish
```

Reproduce the results table and plot:

```bash
python scripts/demo_experiment.py
```

### Browser demo (optional)

```bash
streamlit run app.py
```

Type a message, choose how many images to spread it across, and watch the
per-image PSNR / histogram shift update live.

---

## How it works (internals)

```
message ──split──► [frag0][frag1]...[fragN-1]
                      │      │          │
            ┌─────────┘      │          └──────────┐
            ▼                ▼                      ▼
   cover_1 + frag0    cover_2 + frag1   ...  cover_N + fragN-1
   (LSB embed)        (LSB embed)            (LSB embed)
            │                │                      │
            ▼                ▼                      ▼
        stego_1          stego_2                stego_N
            └────────────────┴───────── decode ────┘
                     reorder by seq, verify password, join
```

- **`src/lsb.py`** — writes/reads payload bits in the least significant bit of each
  RGB channel; appends a delimiter so the decoder knows where a fragment ends.
- **`src/codec.py`** — frames each fragment (magic tag, single-digit sequence
  number, optional password). Documents the 9-image limit.
- **`src/multi_image.py`** — splits the message, embeds fragments across covers,
  and reassembles on decode.
- **`src/metrics.py`** — PSNR, histogram L1 distance, LSB-change count.

Output images are saved as **PNG** (lossless) — JPEG re-compression would destroy
the LSBs and the hidden data with them.

---

## Tests

```bash
pytest -q
```

Covers exact round-trip recovery, Unicode messages, password rejection, image-count
bounds, and the fragment codec.

---

## Limitations & future work

- **9-image cap** from the single-digit index (explained above); extendable with a
  length-prefixed index.
- **LSB is fragile to re-compression** — robust against histogram analysis, but not
  against lossy transforms; a DCT/transform-domain variant would survive JPEG.
- Password provides retrieval gating, not strong encryption — a real deployment
  would AES-encrypt the payload before embedding.

## License

MIT © Shivam Godayal
