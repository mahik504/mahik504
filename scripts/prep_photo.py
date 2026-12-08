#!/usr/bin/env python3
"""Prepare Mahaveer's GitHub profile portrait (night-skyline silhouette) for dark-canvas ASCII SVG.

Designed specifically for dramatic low-key / rim-lit photography:
  1. Crops cleanly around the subject, suit lapels/tie, balcony rail, and city skyline,
     omitting empty upper sky & corner lamp flare.
  2. Enhances local contrast (tiled CLAHE) while lifting rim-lit silhouette edges
     (hair, jacket shoulders, lapels, shirt, tie) via Sobel/DoG edge fusion so the
     dark suit reads unmistakably against the glittering night skyline.
  3. Applies a clean vertical sky vignette so the upper void melts smoothly into spaces.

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


def local_clahe(gray: np.ndarray, grid: int = 8, clip: float = 2.4) -> np.ndarray:
    """Pure-NumPy tiled CLAHE local contrast enhancement."""
    h, w = gray.shape
    out = np.zeros_like(gray, dtype=np.float32)
    weight = np.zeros_like(gray, dtype=np.float32)

    tile_h = max(16, h // grid)
    tile_w = max(16, w // grid)
    stride_h = max(8, tile_h // 2)
    stride_w = max(8, tile_w // 2)

    wy = np.hanning(tile_h)
    wx = np.hanning(tile_w)
    win = np.outer(wy, wx).astype(np.float32) + 1e-4

    ys = list(range(0, max(1, h - tile_h + 1), stride_h))
    if ys[-1] + tile_h < h:
        ys.append(h - tile_h)
    xs = list(range(0, max(1, w - tile_w + 1), stride_w))
    if xs[-1] + tile_w < w:
        xs.append(w - tile_w)

    for y0 in ys:
        for x0 in xs:
            y1, x1 = y0 + tile_h, x0 + tile_w
            patch = gray[y0:y1, x0:x1]
            vals = np.clip(patch, 0, 255).astype(np.uint8)
            hist = np.bincount(vals.ravel(), minlength=256).astype(np.float32)
            limit = clip * hist.mean()
            excess = np.maximum(hist - limit, 0.0).sum()
            hist = np.minimum(hist, limit) + excess / 256.0
            cdf = np.cumsum(hist)
            cdf = (cdf - cdf.min()) / max(1e-5, cdf.max() - cdf.min())
            idx = np.clip(patch, 0, 255).astype(np.uint8)
            eq = cdf[idx]
            out[y0:y1, x0:x1] += eq * win
            weight[y0:y1, x0:x1] += win

    blended = out / np.maximum(weight, 1e-5)
    return np.clip(blended * 255.0, 0.0, 255.0).astype(np.float32)


def prep_portrait(inp_path: str, out_path: str) -> None:
    im = Image.open(inp_path).convert("L")
    w, h = im.size

    # Crop tightly around Mahaveer + city skyline, omitting empty sky & top-left streetlamp glare
    cx0 = int(w * 0.12)
    cx1 = int(w * 0.88)
    cy0 = int(h * 0.27)
    cy1 = h
    cropped = im.crop((cx0, cy0, cx1, cy1))
    arr = np.array(cropped, dtype=np.float32)

    # 1. Gentle contrast lift so shirt, tie, rim-light, and suit contours separate cleanly
    norm = np.clip(arr / 255.0, 0.0, 1.0)
    lifted = np.power(norm, 0.72) * 255.0

    # 2. Local contrast for skyline windows, collar, and coat edge
    clahe = local_clahe(lifted, grid=7, clip=2.0)
    base = 0.68 * lifted + 0.32 * clahe

    # 3. Crisp rim-light / lapel / jawline contour accent
    base_im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="L")
    fine = np.array(base_im.filter(ImageFilter.GaussianBlur(radius=0.9)), dtype=np.float32)
    coarse = np.array(base_im.filter(ImageFilter.GaussianBlur(radius=3.2)), dtype=np.float32)
    edges = np.clip(np.abs(fine - coarse) * 1.55, 0.0, 115.0)

    # 4. Suppress grainy dark night sky + top-left streetlamp trail without touching hair halo
    ch, cw = arr.shape
    yy = np.linspace(0.0, 1.0, ch, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, cw, dtype=np.float32)[None, :]
    sky_suppress = np.where((yy < 0.29) & (arr < 28.0), 0.0, 1.0).astype(np.float32)
    lamp_suppress = np.where((yy < 0.36) & (xx < 0.30), 0.0, 1.0).astype(np.float32)
    edge_vignette = 1.0 - 0.38 * np.power(np.abs(xx - 0.5) * 2.0, 3.0)
    combined = np.clip((base + 0.55 * edges) * sky_suppress * lamp_suppress * edge_vignette, 0.0, 255.0)

    # 5. Clean percentile stretch so dark sky/grain becomes pure 0 (empty space)
    lo, hi = np.percentile(combined, [38, 98.8])
    final = np.clip((combined - lo) / max(1.0, hi - lo), 0.0, 1.0) * 255.0
    final_u8 = final.astype(np.uint8)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    Image.fromarray(final_u8, mode="L").save(out_path)
    print(f"wrote {out_path} ({final_u8.shape[1]}x{final_u8.shape[0]})")


if __name__ == "__main__":
    inp = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IN
    out = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT
    prep_portrait(inp, out)
