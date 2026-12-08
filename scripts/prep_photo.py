#!/usr/bin/env python3
"""Prepare Mahaveer's GitHub profile portrait (night-skyline silhouette) for dithered terminal SVG.

Tuned for low-key rim-lit night skyline photography so Floyd-Steinberg block-shade
dithering resolves the subject cleanly at GitHub README card widths:
  1. Waist-up crop centering Mahaveer's face profile, hair rim-light, collar/tie,
     suit lapels, and city skyline while dropping empty upper sky.
  2. Smooth vertical horizon-veil subtraction preserving bright central rim highlights.
  3. Non-linear shadow lift (gamma 0.50), gentle unsharp mask, and a clean dark floor
     so background noise maps cleanly to blank space.

Usage:
    python scripts/prep_photo.py [input_image] [output_png]
"""
from __future__ import annotations

import os
import sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_IN = os.path.join(HERE, "..", "assets", "source-photo.jpg")
DEFAULT_OUT = os.path.join(HERE, "..", "assets", "source-prepped.png")


def prep_portrait(inp_path: str, out_path: str) -> None:
    """Crop, lift rim-lit contours, and clean dark-sky haze into source-prepped.png."""
    im = Image.open(inp_path).convert("L")
    w, h = im.size

    # Waist-up crop focused tightly on portrait + night cityscape
    crop = im.crop((int(w * 0.21), int(h * 0.30), int(w * 0.79), int(h * 0.85)))
    arr = np.array(crop, dtype=np.float32)

    ch, cw = arr.shape
    yy = np.linspace(0.0, 1.0, ch, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, cw, dtype=np.float32)[None, :]

    # Subtract smooth upper-sky smog veil while shielding center hair/face highlights
    subj = np.exp(-((xx - 0.49) ** 2) / (2 * 0.20 ** 2))
    veil = 24.0 * np.clip(1.0 - yy / 0.50, 0.0, 1.0) * (1.0 - 0.65 * subj)
    clean = np.maximum(0.0, arr - veil - 8.0)

    # Gamma lift brings out jacket shoulder, jawline, and collar separation
    lifted = np.power(np.clip(clean / 210.0, 0.0, 1.0), 0.50) * 255.0
    lim = Image.fromarray(lifted.astype(np.uint8), mode="L")
    blur = np.array(lim.filter(ImageFilter.GaussianBlur(radius=2.0)), dtype=np.float32)
    sharp = np.clip(lifted + 0.72 * (lifted - blur), 0.0, 255.0)

    # Clean black floor so dark suit & night void render without stray dots
    sharp = np.where(sharp < 26.0, 0.0, (sharp - 26.0) * (255.0 / 229.0))
    final_u8 = np.clip(sharp, 0, 255).astype(np.uint8)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    Image.fromarray(final_u8, mode="L").save(out_path)
    print(f"wrote {out_path} ({final_u8.shape[1]}x{final_u8.shape[0]})")


if __name__ == "__main__":
    inp = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IN
    out = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT
    prep_portrait(inp, out)
