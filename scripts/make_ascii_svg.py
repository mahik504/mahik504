#!/usr/bin/env python3
"""Convert source-prepped.png into a self-typing Solar System dithered terminal SVG.

Matches the cosmic terminal look:
  - Deep starry space frame (#091124 -> #040711) with macOS chrome & amber cursor
  - Serpentine Floyd-Steinberg dithering across block shades (" .░▒▓█") so crisp
    halftone contours hold up cleanly at GitHub README card scale (~370px wide)
  - One-shot SMIL row-by-row left-to-right clip reveal (~5.2s) that freezes cleanly
  - Respects STATIC=1 env var for instant static inspection previews

Usage:
    python scripts/make_ascii_svg.py [input_png] [output_svg]
"""
from __future__ import annotations

import html
import os
import random
import sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "assets", "source-prepped.png")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "assets", "portrait-ascii.svg")

# High-res 2x coordinate grid -> rendered at width="42%" with 10px transparent right gutter
COLS = int(os.environ.get("COLS", "136"))
CARD_W = 730
GAP_R = 10
CANVAS_W = CARD_W + GAP_R  # 740 total viewBox width -> 42.0% of 1760
CANVAS_H = 808
TITLEBAR_H = 48
STATUS_H = 48
PAD_X = 24
CHROME_PAD_X = 28
PAD_TOP = 14

ART_W = CARD_W - PAD_X * 2  # 682
CELL_W = ART_W / COLS
CELL_H = CELL_W * 1.82
ROWS = int((CANVAS_H - TITLEBAR_H - STATUS_H - PAD_TOP * 2) // CELL_H)
ART_H = ROWS * CELL_H

# Monotonic ink-density ramp for dark canvas: space + soft dot + Unicode shade blocks
RAMP = " .░▒▓█"

BG_TOP = "#0c121e"
BG_BOT = "#070a12"
FRAME = "#1f293d"
TITLE_TEXT = "#94a3b8"
INK = "#e2e8f6"
GOLD = "#f3b93f"

ROW_DUR = 5.2 / max(1, ROWS)
STAGGER = ROW_DUR


def build_stars(seed: int = 504, count: int = 44) -> str:
    """Deterministic background starfield inside the portrait terminal frame."""
    rng = random.Random(seed)
    stars = []
    for idx in range(count):
        sx = rng.uniform(16, CARD_W - 16)
        sy = rng.uniform(TITLEBAR_H + 14, CANVAS_H - STATUS_H - 14)
        sr = rng.uniform(0.7, 1.5)
        so = rng.uniform(0.18, 0.58)
        col = "#fde68a" if idx % 6 == 0 else "#cbd5e1"
        if idx % 9 == 0:
            s = sr * 3.0
            stars.append(
                f'<path d="M{sx:.1f},{sy-s:.1f} L{sx+s*0.25:.1f},{sy-s*0.25:.1f} L{sx+s:.1f},{sy:.1f} '
                f'L{sx+s*0.25:.1f},{sy+s*0.25:.1f} L{sx:.1f},{sy+s:.1f} L{sx-s*0.25:.1f},{sy+s*0.25:.1f} '
                f'L{sx-s:.1f},{sy:.1f} L{sx-s*0.25:.1f},{sy-s*0.25:.1f} Z" fill="{col}" opacity="{so:.2f}"/>'
            )
        else:
            stars.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{sr:.2f}" fill="{col}" opacity="{so:.2f}"/>')
    return "".join(stars)


def floyd_steinberg_rows(canvas: Image.Image, ramp: str = RAMP) -> list[str]:
    """Quantize a grayscale grid into a text ramp with serpentine Floyd-Steinberg error diffusion."""
    w, h = canvas.size
    px = canvas.load()
    buf = [[float(px[x, y]) for x in range(w)] for y in range(h)]
    levels = len(ramp) - 1
    step = 255.0 / max(1, levels)

    rows_txt: list[str] = []
    for y in range(h):
        xs = range(w) if y % 2 == 0 else range(w - 1, -1, -1)
        sign = 1 if y % 2 == 0 else -1
        row_chars = [" "] * w
        for x in xs:
            old = buf[y][x]
            q_idx = max(0, min(levels, int(round(old / step))))
            new = q_idx * step
            row_chars[x] = ramp[q_idx]
            err = old - new
            if 0 <= x + sign < w:
                buf[y][x + sign] += err * 7.0 / 16.0
            if y + 1 < h:
                if 0 <= x - sign < w:
                    buf[y + 1][x - sign] += err * 3.0 / 16.0
                buf[y + 1][x] += err * 5.0 / 16.0
                if 0 <= x + sign < w:
                    buf[y + 1][x + sign] += err * 1.0 / 16.0
        rows_txt.append("".join(row_chars))
    return rows_txt


def make_ascii_svg(src_path: str, out_path: str) -> None:
    """Render the prepped portrait grayscale PNG as a self-typing terminal SVG."""
    static = bool(os.environ.get("STATIC"))
    im = Image.open(src_path).convert("L")

    # Preserve exact aspect ratio inside (ART_W x ART_H), anchored near bottom status bar
    src_aspect = im.width / max(1, im.height)
    fit_h_px = ART_H
    fit_w_px = fit_h_px * src_aspect
    if fit_w_px > ART_W:
        fit_w_px = ART_W
        fit_h_px = fit_w_px / src_aspect
    fit_cols = max(1, min(COLS, round(fit_w_px / CELL_W)))
    fit_rows = max(1, min(ROWS, round(fit_h_px / CELL_H)))
    resized = im.resize((fit_cols, fit_rows), Image.Resampling.LANCZOS)

    canvas = Image.new("L", (COLS, ROWS), 0)
    off_x = (COLS - fit_cols) // 2
    off_y = (ROWS - fit_rows) // 2
    canvas.paste(resized, (off_x, off_y))

    rows_txt = floyd_steinberg_rows(canvas, RAMP)

    art_top = TITLEBAR_H + (CANVAS_H - TITLEBAR_H - STATUS_H - ART_H) / 2.0
    font_size = CELL_H * 0.90
    font_family = "'Cascadia Mono', 'SF Mono', Menlo, Consolas, 'DejaVu Sans Mono', 'Liberation Mono', monospace"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_W}" height="{CANVAS_H}" '
        f'viewBox="0 0 {CANVAS_W} {CANVAS_H}" role="img" '
        f'aria-label="Mahaveer Singh Gehlot Dithered Terminal Portrait" '
        f'font-family="{font_family}">',
        '<style>'
        '@media (prefers-reduced-motion: reduce){.anim{display:none!important}}'
        '</style>',
        '<defs>',
        '<linearGradient id="pbg" x1="0" y1="0" x2="0" y2="1">',
        f'<stop offset="0%" stop-color="{BG_TOP}"/><stop offset="100%" stop-color="{BG_BOT}"/>',
        '</linearGradient>',
        '<linearGradient id="psheen" x1="0" y1="0" x2="0.85" y2="0.75">',
        '<stop offset="0%" stop-color="#ffffff" stop-opacity="0.042"/>',
        '<stop offset="38%" stop-color="#bae6fd" stop-opacity="0.012"/>',
        '<stop offset="70%" stop-color="#ffffff" stop-opacity="0"/>',
        '</linearGradient>',
        '<linearGradient id="prim" x1="0" y1="0" x2="0" y2="1">',
        '<stop offset="0%" stop-color="#ffffff" stop-opacity="0.20"/>',
        '<stop offset="28%" stop-color="#94a3b8" stop-opacity="0.08"/>',
        '<stop offset="100%" stop-color="#475569" stop-opacity="0.05"/>',
        '</linearGradient>',
        '</defs>',
        f'<rect width="{CARD_W}" height="{CANVAS_H}" rx="20" fill="url(#pbg)"/>',
        f'<rect width="{CARD_W}" height="{CANVAS_H}" rx="20" fill="url(#psheen)"/>',
        build_stars(count=28),
        f'<rect x="0.75" y="0.75" width="{CARD_W-1.5}" height="{CANVAS_H-1.5}" rx="20" fill="none" stroke="url(#prim)" stroke-width="1.2"/>',
        f'<line x1="0" y1="{TITLEBAR_H}" x2="{CARD_W}" y2="{TITLEBAR_H}" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>',
    ]

    for i, dotcol in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        parts.append(f'<circle cx="{CHROME_PAD_X + i*26}" cy="{TITLEBAR_H/2}" r="7.5" fill="{dotcol}"/>')
    parts.append(
        f'<text x="{CARD_W/2}" y="{TITLEBAR_H/2 + 6}" fill="{TITLE_TEXT}" '
        f'font-size="18" text-anchor="middle">mahik504@cosmos:~$ ./portrait.sh</text>'
    )

    for ry, line in enumerate(rows_txt):
        row_y = art_top + ry * CELL_H
        text_y = row_y + CELL_H * 0.82
        delay = ry * STAGGER
        safe = html.escape(line)
        text_el = (
            f'<text xml:space="preserve" x="{PAD_X}" y="{text_y:.1f}" fill="{INK}" '
            f'font-size="{font_size:.1f}" textLength="{ART_W}" lengthAdjust="spacing">{safe}</text>'
        )

        if static:
            parts.append(text_el)
            continue

        parts.append(
            f'<clipPath id="r{ry}"><rect x="{PAD_X}" y="{row_y:.1f}" height="{CELL_H + 0.5:.1f}" width="0">'
            f'<animate attributeName="width" from="0" to="{ART_W}" begin="{delay:.3f}s" '
            f'dur="{ROW_DUR:.3f}s" fill="freeze"/></rect></clipPath>'
        )
        parts.append(f'<g clip-path="url(#r{ry})">{text_el}</g>')
        parts.append(
            f'<rect class="anim" y="{row_y + 1:.1f}" width="{max(6.0, CELL_W):.1f}" height="{CELL_H - 1.5:.1f}" '
            f'fill="{GOLD}" opacity="0">'
            f'<animate attributeName="x" from="{PAD_X}" to="{PAD_X + ART_W}" begin="{delay:.3f}s" '
            f'dur="{ROW_DUR:.3f}s" fill="freeze"/>'
            f'<set attributeName="opacity" to="0.9" begin="{delay:.3f}s"/>'
            f'<set attributeName="opacity" to="0" begin="{delay + ROW_DUR:.3f}s"/></rect>'
        )

    status_line_y = CANVAS_H - STATUS_H
    status_y = status_line_y + 31
    parts.append(f'<line x1="0" y1="{status_line_y}" x2="{CARD_W}" y2="{status_line_y}" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>')
    prompt_str = "mahik504@cosmos:~$ whoami "
    name_str = "Mahaveer Singh Gehlot"
    cursor_anim = (
        ""
        if static
        else '<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.51;1" dur="1.1s" repeatCount="indefinite"/>'
    )
    parts.append(
        f'<text x="{CHROME_PAD_X}" y="{status_y}" fill="{TITLE_TEXT}" font-size="19">'
        f'{prompt_str}<tspan fill="{GOLD}" font-weight="600">{name_str}</tspan>'
        f'<tspan dx="6" fill="{GOLD}">&#9608;{cursor_anim}</tspan></text>'
    )

    parts.append("</svg>")
    svg_str = "".join(parts)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg_str)
    print(f"wrote {out_path} ({len(svg_str)} bytes, {COLS}x{ROWS})")


if __name__ == "__main__":
    make_ascii_svg(SRC, OUT)
