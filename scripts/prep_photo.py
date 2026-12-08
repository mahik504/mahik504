#!/usr/bin/env python3
"""Prepare the portrait photo for clean cosmic monochrome ASCII conversion.

Designed for dark-canvas terminal SVGs:
  1. Removes isolated background dust/star speckles via morphological opening
     while preserving floating elements (butterflies, petals, hair, collar).
  2. Applies local adaptive contrast (tiled contrast normalization) + gentle
     ridge emphasis so floral petals, butterfly wings, beard strokes, and
     coat brushwork stay crisp at ASCII resolution.
  3. Composites onto pure black (#000000) so the background maps to blank
     spaces on the dark Solar System terminal card.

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


def local_clahe(gray: np.ndarray, mask: np.ndarray, grid: int = 8, clip: float = 2.4) -> np.ndarray:
    """Pure-NumPy tiled CLAHE-style local contrast enhancement over foreground."""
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
            pmask = mask[y0:y1, x0:x1] > 0.2
            if pmask.sum() < 32:
                eq = patch / 255.0
            else:
                vals = np.clip(patch[pmask], 0, 255).astype(np.uint8)
                hist = np.bincount(vals, minlength=256).astype(np.float32)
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
    im = Image.open(inp_path).convert("RGB")
    rgb = np.array(im, dtype=np.float32)

    # Compute value & saturation to distinguish painted/photographed subject from dark sky specks
    maxc = rgb.max(axis=2) / 255.0
    minc = rgb.min(axis=2) / 255.0
    sat = (maxc - minc) / (maxc + 1e-4)

    # Foreground seed: bright enough OR colorful enough (captures red beard & blue butterflies)
    seed = ((maxc > 0.21) | ((maxc > 0.12) & (sat > 0.34))).astype(np.uint8) * 255
    mask_im = Image.fromarray(seed, mode="L")
    # Morphological opening removes isolated 1-3px background stars, then close & feather
    mask_im = mask_im.filter(ImageFilter.MinFilter(5))
    mask_im = mask_im.filter(ImageFilter.MaxFilter(9))
    mask_im = mask_im.filter(ImageFilter.GaussianBlur(radius=3.0))
    mask = np.array(mask_im, dtype=np.float32) / 255.0

    # Luminance with vibrant channel lift so orange beard & cyan butterflies read crisply
    luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    chroma_lift = 0.72 * luma + 0.28 * rgb.max(axis=2)

    # Stretch foreground tones cleanly, keeping internal dark shadows (sunflower centers, eyes)
    fg_vals = chroma_lift[mask > 0.35]
    lo, hi = np.percentile(fg_vals, [2, 98.5]) if fg_vals.size > 100 else (0.0, 255.0)
    stretched = np.clip((chroma_lift - lo) / max(1.0, hi - lo), 0.0, 1.0) * 255.0

    # Local adaptive contrast + mild detail crispness
    local = local_clahe(stretched, mask, grid=8, clip=2.0)
    combined = 0.58 * stretched + 0.42 * local

    # Gentle edge/stroke boost (difference of gaussians) so petals & brushwork stay defined
    base_im = Image.fromarray(np.clip(combined, 0, 255).astype(np.uint8), mode="L")
    fine = np.array(base_im.filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32)
    coarse = np.array(base_im.filter(ImageFilter.GaussianBlur(radius=4.5)), dtype=np.float32)
    detail = fine - coarse
    sharpened = np.clip(combined + 0.45 * detail, 0.0, 255.0)

    # Lift foreground floor slightly so dark jacket silhouette remains visible against void,
    # while dark background (mask -> 0) drops cleanly to pure 0 (empty space)
    fg_floor = 26.0 + (sharpened / 255.0) * 229.0
    final_gray = np.clip(fg_floor * mask, 0.0, 255.0).astype(np.uint8)

    # Crop snugly to subject bounding box (preserving butterflies & shoulders) with small cosmic margin
    ys, xs = np.where(mask > 0.12)
    if ys.size > 0 and xs.size > 0:
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        pad_x = max(12, int((x1 - x0) * 0.05))
        pad_top = max(16, int((y1 - y0) * 0.04))
        pad_bot = max(4, int((y1 - y0) * 0.01))
        cx0 = max(0, x0 - pad_x)
        cx1 = min(final_gray.shape[1], x1 + pad_x)
        cy0 = max(0, y0 - pad_top)
        cy1 = min(final_gray.shape[0], y1 + pad_bot)
        final_gray = final_gray[cy0:cy1, cx0:cx1]

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    Image.fromarray(final_gray, mode="L").save(out_path)
    print(f"wrote {out_path} ({final_gray.shape[1]}x{final_gray.shape[0]})")


if __name__ == "__main__":
    inp = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IN
    out = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT
    prep_portrait(inp, out)
