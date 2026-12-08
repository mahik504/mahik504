#!/usr/bin/env python3
"""Render the animated Solar System SVG suite for mahik504 from live telemetry.

Generates self-contained SVGs in assets/:
  - solar-orbits.svg   (880x520)  Orbital hero: Sun portrait, live language planets, repo moons, push comets
  - solar-about.svg    (1004x808) "THE SUN" neofetch telemetry card matching portrait-ascii.svg height/scale
  - moon-01..04.svg    (434x186)  2x2 project cards with custom cosmic schematics and live stars/forks
  - solar-planets.svg  (880x280)  Language mass horizontal bars with smooth scaleX reveal
  - solar-log.svg      (880x286)  53-week indigo->gold cosmic contribution heatmap + Orbit telemetry

Supports STATIC=1 env var for deterministic frozen inspection previews.
"""
from __future__ import annotations

import base64
import io
import json
import math
import os
import random
import textwrap
from html import escape
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
ASSETS = os.path.join(ROOT, "assets")
DATA = os.path.join(ROOT, "data")

SANS = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SFMono-Regular', Menlo, Consolas, 'Liberation Mono', monospace"

BG_TOP = "#0b1120"
BG_BOT = "#060913"
FRAME = "#1e293b"
INK = "#f8fafc"
SILVER = "#cbd5e1"
MUTED = "#7d889d"
GOLD = "#f5c451"
AMBER = "#f59e0b"
CYAN = "#38bdf8"

LANG_META = {
    "JavaScript": {"color": "#f7df1e", "text": "#0f172a", "short": "JS"},
    "HTML": {"color": "#e34f26", "text": "#ffffff", "short": "H5"},
    "TypeScript": {"color": "#3178c6", "text": "#ffffff", "short": "TS"},
    "Python": {"color": "#3b82f6", "text": "#ffffff", "short": "PY"},
    "Go": {"color": "#00add8", "text": "#06202a", "short": "GO"},
    "Jupyter Notebook": {"color": "#f37626", "text": "#ffffff", "short": "NB"},
    "CSS": {"color": "#6366f1", "text": "#ffffff", "short": "CS"},
}


def starfield(w: int, h: int, count: int, seed: int, min_y: int = 12, max_y_pad: int = 12, twinkle: bool = False, static: bool = False) -> str:
    rng = random.Random(seed)
    out = []
    for idx in range(count):
        x = rng.uniform(14, w - 14)
        y = rng.uniform(min_y, h - max_y_pad)
        r = rng.uniform(0.65, 1.55)
        op = rng.uniform(0.18, 0.72)
        color = "#f8fafc" if idx % 7 else "#fde68a"
        if twinkle and not static and idx % 11 == 0:
            dur = rng.uniform(3.2, 5.4)
            begin = rng.uniform(0.0, 2.5)
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{color}" opacity="{op:.2f}">'
                f'<animate attributeName="opacity" values="{op:.2f};0.12;{op:.2f}" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
                f'</circle>'
            )
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{color}" opacity="{op:.2f}"/>')
    return "".join(out)


def card_shell(w: int, h: int, rx: int, grad_id: str, star_count: int, seed: int, glow_cx: str = "50%", glow_cy: str = "20%", static: bool = False) -> str:
    return (
        f'<defs>'
        f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{BG_TOP}"/><stop offset="100%" stop-color="{BG_BOT}"/>'
        f'</linearGradient>'
        f'<radialGradient id="{grad_id}_g" cx="{glow_cx}" cy="{glow_cy}" r="65%">'
        f'<stop offset="0%" stop-color="#38bdf8" stop-opacity="0.06"/>'
        f'<stop offset="55%" stop-color="#6366f1" stop-opacity="0.03"/>'
        f'<stop offset="100%" stop-color="{BG_BOT}" stop-opacity="0"/>'
        f'</radialGradient>'
        f'</defs>'
        f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#{grad_id})"/>'
        f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#{grad_id}_g)"/>'
        f'{starfield(w, h, star_count, seed, twinkle=True, static=static)}'
        f'<rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="{rx}" fill="none" stroke="{FRAME}" stroke-width="1.2"/>'
    )


def lang_badge(lang: str, cx: float, cy: float, r: float = 16.0) -> str:
    meta = LANG_META.get(lang, {"color": "#64748b", "text": "#ffffff", "short": lang[:2].upper()})
    col = meta["color"]
    txt = meta["text"]
    short = meta["short"]

    # Crisp inline vector emblem inside a planet circle
    inner = ""
    if lang == "JavaScript":
        inner = (
            f'<rect x="{cx - r*0.58:.1f}" y="{cy - r*0.58:.1f}" width="{r*1.16:.1f}" height="{r*1.16:.1f}" rx="{r*0.24:.1f}" fill="{col}"/>'
            f'<text x="{cx + r*0.08:.1f}" y="{cy + r*0.36:.1f}" fill="{txt}" font-family="{SANS}" font-size="{r*0.86:.1f}" font-weight="800" text-anchor="middle">JS</text>'
        )
    elif lang == "TypeScript":
        inner = (
            f'<rect x="{cx - r*0.58:.1f}" y="{cy - r*0.58:.1f}" width="{r*1.16:.1f}" height="{r*1.16:.1f}" rx="{r*0.24:.1f}" fill="{col}"/>'
            f'<text x="{cx + r*0.06:.1f}" y="{cy + r*0.36:.1f}" fill="{txt}" font-family="{SANS}" font-size="{r*0.84:.1f}" font-weight="800" text-anchor="middle">TS</text>'
        )
    elif lang == "HTML":
        s = r * 0.62
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}"/>'
            f'<polygon points="{cx-s*0.85:.1f},{cy-s*0.85:.1f} {cx+s*0.85:.1f},{cy-s*0.85:.1f} {cx+s*0.7:.1f},{cy+s*0.65:.1f} {cx:.1f},{cy+s*0.95:.1f} {cx-s*0.7:.1f},{cy+s*0.65:.1f}" fill="none" stroke="#fff" stroke-width="{max(1.2, r*0.1):.1f}"/>'
            f'<text x="{cx:.1f}" y="{cy + r*0.28:.1f}" fill="#fff" font-family="{SANS}" font-size="{r*0.68:.1f}" font-weight="800" text-anchor="middle">5</text>'
        )
    elif lang == "Python":
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#1e3a5f"/>'
            f'<path d="M{cx - r*0.42:.1f},{cy - r*0.08:.1f} v-{r*0.34:.1f} q0,-{r*0.24:.1f} {r*0.42:.1f},-{r*0.24:.1f} q{r*0.42:.1f},0 {r*0.42:.1f},{r*0.24:.1f} v{r*0.26:.1f} h-{r*0.56:.1f} v{r*0.14:.1f} h{r*0.62:.1f} q{r*0.18:.1f},0 {r*0.18:.1f},{r*0.28:.1f} q0,{r*0.28:.1f} -{r*0.32:.1f},{r*0.28:.1f}" fill="#3b82f6"/>'
            f'<path d="M{cx + r*0.42:.1f},{cy + r*0.08:.1f} v{r*0.34:.1f} q0,{r*0.24:.1f} -{r*0.42:.1f},{r*0.24:.1f} q-{r*0.42:.1f},0 -{r*0.42:.1f},-{r*0.24:.1f} v-{r*0.26:.1f} h{r*0.56:.1f} v-{r*0.14:.1f} h-{r*0.62:.1f} q-{r*0.18:.1f},0 -{r*0.18:.1f},-{r*0.28:.1f} q0,-{r*0.28:.1f} {r*0.32:.1f},-{r*0.28:.1f}" fill="#f5c451"/>'
            f'<circle cx="{cx - r*0.16:.1f}" cy="{cy - r*0.46:.1f}" r="{r*0.08:.1f}" fill="#fff"/>'
            f'<circle cx="{cx + r*0.16:.1f}" cy="{cy + r*0.46:.1f}" r="{r*0.08:.1f}" fill="#0f172a"/>'
        )
    elif lang == "Go":
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}"/>'
            f'<text x="{cx:.1f}" y="{cy + r*0.3:.1f}" fill="{txt}" font-family="{SANS}" font-size="{r*0.82:.1f}" font-weight="900" font-style="italic" text-anchor="middle">GO</text>'
        )
    else:
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}"/>'
            f'<text x="{cx:.1f}" y="{cy + r*0.3:.1f}" fill="{txt}" font-family="{MONO}" font-size="{r*0.74:.1f}" font-weight="700" text-anchor="middle">{escape(short)}</text>'
        )
    return (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 3:.1f}" fill="{col}" opacity="0.16"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#0b1120"/>'
        f'{inner}'
    )


def sun_portrait_b64() -> str:
    src = os.path.join(ASSETS, "source-photo.jpg")
    im = Image.open(src).convert("RGB")
    # Center nicely on the face + floral crown + butterflies
    w, h = im.size
    crop_side = int(min(w, h) * 0.84)
    left = (w - crop_side) // 2
    top = int((h - crop_side) * 0.14)
    crop = im.crop((left, top, left + crop_side, top + crop_side)).resize((180, 180), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    crop.save(buf, format="JPEG", quality=88, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def render_orbits(telemetry: dict, contrib: dict, static: bool) -> str:
    w, h = 880, 520
    cx, cy = 440.0, 266.0
    avatar_b64 = sun_portrait_b64()
    langs = telemetry["languages"][:5]
    comets = telemetry.get("comets", [])[:2]

    css = """
    @keyframes floatSlow { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-4px); } }
    @keyframes fadeUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
    @keyframes corona { 0%,100% { opacity: 0.85; transform: scale(1); } 50% { opacity: 1; transform: scale(1.06); } }
    .pf { animation: floatSlow 5.5s ease-in-out infinite; transform-box: fill-box; }
    .fade { opacity: 0; animation: fadeUp 0.8s cubic-bezier(.2,.8,.2,1) both; transform-box: fill-box; }
    .cor { animation: corona 4.5s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
    @media (prefers-reduced-motion: reduce) {
      .pf, .fade, .cor { animation: none !important; opacity: 1 !important; transform: none !important; }
    }
    """
    if static:
        css += ".pf,.fade,.cor{animation:none!important;opacity:1!important;transform:none!important}"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Mahaveer Singh Gehlot Solar System">',
        f'<style>{css}</style>',
        card_shell(w, h, 14, "orbitbg", 145, 504, "50%", "51%", static=static),
        '<defs>',
        '<radialGradient id="sunCorona" cx="50%" cy="50%" r="50%">',
        '<stop offset="0%" stop-color="#fde68a" stop-opacity="0.58"/>',
        '<stop offset="42%" stop-color="#f59e0b" stop-opacity="0.22"/>',
        '<stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>',
        '</radialGradient>',
        '<clipPath id="sunClip"><circle cx="440" cy="266" r="41"/></clipPath>',
        '<linearGradient id="cometTailA" x1="0" y1="0" x2="1" y2="0">',
        '<stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>',
        '<stop offset="100%" stop-color="#f5c451" stop-opacity="0.9"/>',
        '</linearGradient>',
        '<linearGradient id="cometTailB" x1="1" y1="0" x2="0" y2="0">',
        '<stop offset="0%" stop-color="#818cf8" stop-opacity="0"/>',
        '<stop offset="100%" stop-color="#38bdf8" stop-opacity="0.88"/>',
        '</linearGradient>',
        '</defs>',
    ]

    # Header bar labels
    parts.append(
        f'<text x="26" y="34" fill="{SILVER}" font-family="{MONO}" font-size="11.5" letter-spacing="2.2">'
        f'SOLAR SYSTEM &#183; @{escape(telemetry["username"].upper())}</text>'
    )
    parts.append(
        f'<text x="{w - 26}" y="34" fill="{MUTED}" font-family="{MONO}" font-size="11" text-anchor="end">'
        f'<tspan fill="{GOLD}" font-weight="600">{contrib["total_contributions"]:,}</tspan> REVOLUTIONS'
        f'  &#183;  {telemetry["public_repos"]} REPOS  &#183;  MIT-WPU PUNE</text>'
    )

    # Concentric tilted orbit rings
    orbit_radii = [
        (112, 66),
        (166, 98),
        (222, 130),
        (280, 162),
        (338, 192),
    ]
    for i, (rx, ry) in enumerate(orbit_radii):
        parts.append(
            f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx}" ry="{ry}" fill="none" '
            f'stroke="#334155" stroke-opacity="{0.52 - i*0.06:.2f}" stroke-width="1.1" stroke-dasharray="2.5 5.5"/>'
        )

    # Center Sun + glowing corona + embedded Van Gogh portrait
    parts.append(f'<circle class="cor" cx="{cx:.0f}" cy="{cy:.0f}" r="94" fill="url(#sunCorona)"/>')
    parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="50" fill="none" stroke="{GOLD}" stroke-opacity="0.28" stroke-width="1" stroke-dasharray="3 4"/>')
    parts.append(f'<image href="data:image/jpeg;base64,{avatar_b64}" x="399" y="225" width="82" height="82" clip-path="url(#sunClip)" preserveAspectRatio="xMidYMid slice"/>')
    parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="41.5" fill="none" stroke="{GOLD}" stroke-width="2.6"/>')

    # Place top 5 languages squarely onto the 5 orbital rings
    # Balanced angles (deg) around the Sun so labels never collide
    angles_deg = [188, -42, 88, -124, 16]
    planet_radii = [19.0, 17.0, 15.5, 14.5, 13.5]

    for idx, lang_info in enumerate(langs):
        rx, ry = orbit_radii[idx]
        rad = math.radians(angles_deg[idx])
        px = cx + rx * math.cos(rad)
        py = cy + ry * math.sin(rad)
        pr = planet_radii[idx]
        name = lang_info["name"]
        pct = lang_info["percent_int"]
        moons = min(3, max(1, lang_info.get("repo_count", 1)))

        delay = 0.12 + idx * 0.10
        f_dur = 4.6 + idx * 0.6
        parts.append(f'<g class="fade" style="animation-delay:{delay:.2f}s">')
        parts.append(f'<g class="pf" style="animation-duration:{f_dur:.1f}s;animation-delay:{idx*0.4:.1f}s">')
        parts.append(lang_badge(name, px, py, r=pr))

        # Orbiting tiny moon dots beside the planet
        for m_i in range(moons):
            mx = px + pr + 7 + m_i * 7
            my = py - 2
            parts.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="2.3" fill="#e2e8f0" opacity="{0.9 - m_i*0.18:.2f}"/>')

        parts.append(
            f'<text x="{px:.1f}" y="{py + pr + 16:.1f}" fill="{SILVER}" font-family="{SANS}" '
            f'font-size="12" font-weight="500" text-anchor="middle">{escape(name)} '
            f'<tspan fill="{MUTED}">{pct}%</tspan></text>'
        )
        parts.append('</g></g>')

    # Comets (recent pushes) streaking in the outer corners (polygon wedge so gradient renders cleanly!)
    if len(comets) >= 1:
        c0 = comets[0]
        parts.append(
            f'<g class="fade" style="animation-delay:0.65s">'
            f'<g transform="translate(650,92) rotate(-18)">'
            f'<polygon points="0,-0.4 75,-2.3 75,2.3 0,0.4" fill="url(#cometTailA)"/>'
            f'<circle cx="75" cy="0" r="3.4" fill="{GOLD}"/>'
            f'<circle cx="75" cy="0" r="7.5" fill="{GOLD}" opacity="0.26"/>'
            f'</g>'
            f'<text x="728" y="88" fill="{SILVER}" font-family="{MONO}" font-size="10.5">{escape(c0["repo"])}</text>'
            f'<text x="728" y="102" fill="{MUTED}" font-family="{MONO}" font-size="9.5">comet &#183; {escape(c0["pushed_at"])}</text>'
            f'</g>'
        )
    if len(comets) >= 2:
        c1 = comets[1]
        parts.append(
            f'<g class="fade" style="animation-delay:0.78s">'
            f'<g transform="translate(88,412) rotate(-14)">'
            f'<polygon points="70,-0.4 0,-2.2 0,2.2 70,0.4" fill="url(#cometTailB)"/>'
            f'<circle cx="0" cy="0" r="3.1" fill="{CYAN}"/>'
            f'<circle cx="0" cy="0" r="7" fill="{CYAN}" opacity="0.26"/>'
            f'</g>'
            f'<text x="88" y="432" fill="{SILVER}" font-family="{MONO}" font-size="10.5">{escape(c1["repo"])}</text>'
            f'<text x="88" y="445" fill="{MUTED}" font-family="{MONO}" font-size="9.5">comet &#183; {escape(c1["pushed_at"])}</text>'
            f'</g>'
        )

    # Bottom footer inside orbit card
    parts.append(f'<text x="26" y="{h - 18}" fill="{MUTED}" font-family="{MONO}" font-size="10.5">github.com/{escape(telemetry["username"])}</text>')
    parts.append(
        f'<text x="{w - 26}" y="{h - 18}" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="end">'
        f'planets = languages  &#183;  moons = repos  &#183;  comets = recent pushes</text>'
    )
    parts.append('</svg>')
    return "".join(parts)


def render_about_neofetch(telemetry: dict, contrib: dict, static: bool) -> str:
    # Exact 2x coordinate system matching portrait-ascii.svg (CANVAS_H=808, TITLEBAR=48, STATUS=48)
    # 10px transparent left gutter so portrait (740) + about (1020) = 1760 flush at 42% + 57.9%
    gap_l = 10
    w = 1010
    total_w = w + gap_l  # 1020
    h = 808
    titlebar_h = 48
    status_h = 48
    pad_x = 46

    css = """
    @keyframes rowIn { from { opacity: 0; transform: translateX(12px); } to { opacity: 1; transform: translateX(0); } }
    @keyframes pulseDot { 0%,100% { opacity: 1; } 50% { opacity: 0.35; } }
    .ln { opacity: 0; animation: rowIn 0.55s cubic-bezier(.2,.8,.2,1) both; transform-box: fill-box; }
    .dot { animation: pulseDot 2.2s ease-in-out infinite; }
    @media (prefers-reduced-motion: reduce) {
      .ln, .dot { animation: none !important; opacity: 1 !important; transform: none !important; }
    }
    """
    if static:
        css += ".ln,.dot{animation:none!important;opacity:1!important;transform:none!important}"

    cur_s = contrib["current_streak"]["length"]
    long_s = contrib["longest_streak"]["length"]
    best = contrib["best_day"]

    rows = [
        ("NOW", "Limitless Claude v8.5  \u00b7  Orchestra v5.5"),
        ("FLAGSHIPS", "AstroVerse (EvoMoE)  \u00b7  XplainAI (2D/3D)"),
        ("STUDIO", "Code&Paint  \u00b7  Code&Colors  \u00b7  LYRA"),
        ("HONORS", "IIIT Pune Hackathon Finalist"),
        ("STACK", "JavaScript  \u00b7  TypeScript  \u00b7  Python  \u00b7  Go  \u00b7  PyTorch"),
        ("ORBIT", f'{telemetry["public_repos"]} repos  \u00b7  {telemetry["total_stars"]} stars  \u00b7  {contrib["total_contributions"]:,} commits (1y)'),
        ("STREAK", f'{cur_s}d active  \u00b7  {long_s}d longest  \u00b7  best {best["count"]} ({best["date"]})'),
    ]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h}" viewBox="0 0 {total_w} {h}" role="img" aria-label="THE SUN Neofetch Profile">',
        f'<style>{css}</style>',
        f'<g transform="translate({gap_l},0)">',
        card_shell(w, h, 20, "aboutbg", 52, 709, "82%", "28%", static=static),
        f'<line x1="0" y1="{titlebar_h}" x2="{w}" y2="{titlebar_h}" stroke="{FRAME}" stroke-width="1.5"/>',
    ]

    for i, dotcol in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        parts.append(f'<circle cx="{32 + i*26}" cy="{titlebar_h/2}" r="7.5" fill="{dotcol}"/>')
    parts.append(
        f'<text x="{w/2}" y="{titlebar_h/2 + 6}" fill="{MUTED}" font-family="{MONO}" '
        f'font-size="18" text-anchor="middle">mahik504@cosmos: ~$ neofetch --sun</text>'
    )

    y = 104
    parts.append(
        f'<g class="ln" style="animation-delay:0.05s">'
        f'<text x="{pad_x}" y="{y}" fill="{GOLD}" font-family="{MONO}" font-size="18" font-weight="600" letter-spacing="3">THE SUN &#183; @MAHIK504</text>'
        f'</g>'
    )
    y += 54
    parts.append(
        f'<g class="ln" style="animation-delay:0.12s">'
        f'<text x="{pad_x}" y="{y}" fill="{INK}" font-family="{SANS}" font-size="44" font-weight="700">{escape(telemetry["name"])}</text>'
        f'</g>'
    )
    y += 40
    parts.append(
        f'<g class="ln" style="animation-delay:0.19s">'
        f'<text x="{pad_x}" y="{y}" fill="{SILVER}" font-family="{SANS}" font-size="21">CS undergrad at MIT-WPU Pune. Building ML pipelines I can</text>'
        f'</g>'
    )
    y += 30
    parts.append(
        f'<g class="ln" style="animation-delay:0.24s">'
        f'<text x="{pad_x}" y="{y}" fill="{SILVER}" font-family="{SANS}" font-size="21">defend line by line, agent runtimes, and tools people can clone.</text>'
        f'</g>'
    )
    y += 28
    parts.append(f'<line x1="{pad_x}" y1="{y}" x2="{w - pad_x}" y2="{y}" stroke="{FRAME}" stroke-width="1.5"/>')

    y += 48
    label_x = pad_x
    val_x = pad_x + 178
    for idx, (key, val) in enumerate(rows):
        delay = 0.30 + idx * 0.08
        parts.append(
            f'<g class="ln" style="animation-delay:{delay:.2f}s">'
            f'<text x="{label_x}" y="{y}" fill="{GOLD}" font-family="{MONO}" font-size="19" font-weight="600">{escape(key)}</text>'
            f'<text x="{val_x}" y="{y}" fill="{INK}" font-family="{MONO}" font-size="19">{escape(val)}</text>'
            f'</g>'
        )
        y += 50

    # Subtle bottom highlight tags inside the card (no hype, real credentials)
    pills = [
        ("MIT-WPU CET, Pune", "#1e293b", SILVER),
        ("IIIT Pune Finalist", "#172554", "#93c5fd"),
        ("Open Source", "#1f1909", GOLD),
    ]
    px_cursor = pad_x
    pill_y = h - status_h - 54
    for i, (plabel, pbg, pfg) in enumerate(pills):
        pw = len(plabel) * 11.4 + 34
        delay = 0.90 + i * 0.07
        parts.append(
            f'<g class="ln" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{px_cursor:.0f}" y="{pill_y}" width="{pw:.0f}" height="34" rx="17" fill="{pbg}" stroke="{FRAME}" stroke-width="1"/>'
            f'<text x="{px_cursor + pw/2:.0f}" y="{pill_y + 22}" fill="{pfg}" font-family="{MONO}" font-size="15.5" text-anchor="middle">{escape(plabel)}</text>'
            f'</g>'
        )
        px_cursor += pw + 14

    # Bottom matching status bar
    status_line_y = h - status_h
    status_y = status_line_y + 31
    parts.append(f'<line x1="0" y1="{status_line_y}" x2="{w}" y2="{status_line_y}" stroke="{FRAME}" stroke-width="1.5"/>')
    parts.append(
        f'<circle class="dot" cx="{pad_x + 7}" cy="{status_line_y + status_h/2}" r="5.5" fill="#22c55e"/>'
        f'<text x="{pad_x + 24}" y="{status_y}" fill="{MUTED}" font-family="{MONO}" font-size="18.5">'
        f'status: <tspan fill="{SILVER}">shipping in public</tspan></text>'
    )
    parts.append(
        f'<text x="{w - pad_x}" y="{status_y}" fill="{MUTED}" font-family="{MONO}" font-size="18" text-anchor="end">'
        f'India (IST)</text>'
    )

    parts.append('</g></svg>')
    return "".join(parts)


def moon_schematic(kind: str, x: float, y: float, w: float, h: float) -> str:
    """Draw a custom cosmic mini schematic thumbnail inside each Moon card."""
    box = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#050811" stroke="#1e293b" stroke-width="1"/>'
    if kind == "transit":
        # AstroVerse: folded light curve dip + star
        return (
            box
            + f'<line x1="{x+10}" y1="{y+22}" x2="{x+w-10}" y2="{y+22}" stroke="#1e293b" stroke-dasharray="2 3"/>'
            + f'<path d="M{x+10},{y+22} L{x+40},{y+22} Q{x+48},{y+22} {x+53},{y+54} Q{x+58},{y+64} {x+63},{y+54} Q{x+68},{y+22} {x+76},{y+22} L{x+w-10},{y+22}" fill="none" stroke="{CYAN}" stroke-width="2.2" stroke-linecap="round"/>'
            + f'<circle cx="{x+58}" cy="{y+58}" r="3" fill="{GOLD}"/>'
            + f'<text x="{x+10}" y="{y+h-9}" fill="{MUTED}" font-family="{MONO}" font-size="8.5">EvoMoE &#183; TESS dip</text>'
        )
    if kind == "router":
        # Limitless Claude: gateway routing fanout
        gx, gy = x + 24, y + h / 2 - 4
        nodes = [(x + 86, y + 16), (x + 92, y + 36), (x + 86, y + 56)]
        lines = "".join(
            f'<path d="M{gx},{gy} C{gx+28},{gy} {nx-24},{ny} {nx},{ny}" fill="none" stroke="#38bdf8" stroke-opacity="0.65" stroke-width="1.6"/>'
            f'<circle cx="{nx}" cy="{ny}" r="4" fill="{GOLD if i==0 else CYAN}"/>'
            for i, (nx, ny) in enumerate(nodes)
        )
        return (
            box
            + lines
            + f'<circle cx="{gx}" cy="{gy}" r="6.5" fill="{GOLD}"/>'
            + f'<text x="{x+10}" y="{y+h-9}" fill="{MUTED}" font-family="{MONO}" font-size="8.5">6 tiers &#183; &lt;2s route</text>'
        )
    if kind == "control":
        # Orchestra: hub and spoke adapters
        hx, hy = x + w / 2, y + h / 2 - 5
        spokes = [(-32, -16), (32, -16), (-36, 14), (36, 14), (0, -24)]
        lines = "".join(
            f'<line x1="{hx}" y1="{hy}" x2="{hx+dx}" y2="{hy+dy}" stroke="#6366f1" stroke-width="1.4" stroke-opacity="0.7"/>'
            f'<circle cx="{hx+dx}" cy="{hy+dy}" r="3.6" fill="#a5b4fc"/>'
            for dx, dy in spokes
        )
        return (
            box
            + lines
            + f'<circle cx="{hx}" cy="{hy}" r="6" fill="{GOLD}"/>'
            + f'<text x="{x+10}" y="{y+h-9}" fill="{MUTED}" font-family="{MONO}" font-size="8.5">5 hosts &#183; v5.5.0</text>'
        )
    # XplainAI: epistemic claim-evidence graph
    pts = [(x + 22, y + 48), (x + 48, y + 20), (x + 76, y + 32), (x + 96, y + 52), (x + 60, y + 56)]
    edges = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 2)]
    el = "".join(
        f'<line x1="{pts[a][0]}" y1="{pts[a][1]}" x2="{pts[b][0]}" y2="{pts[b][1]}" stroke="#38bdf8" stroke-opacity="0.55" stroke-width="1.4"/>'
        for a, b in edges
    )
    nl = "".join(
        f'<circle cx="{px}" cy="{py}" r="{4.5 if i in (1,2) else 3.2}" fill="{GOLD if i==1 else CYAN}"/>'
        for i, (px, py) in enumerate(pts)
    )
    return box + el + nl + f'<text x="{x+10}" y="{y+h-9}" fill="{MUTED}" font-family="{MONO}" font-size="8.5">claim &#8594; evidence</text>'


def render_moon_card(moon: dict, static: bool) -> str:
    w, h = 434, 186
    idx = moon["index"]
    # 6px transparent inner gutter (right on odd moons 1/3, left on even moons 2/4) -> total 440px -> flush 49.9% x 2
    total_w = 440
    offset_x = 6 if idx % 2 == 0 else 0
    lang = moon["language"]
    meta = LANG_META.get(lang, {"color": "#64748b", "text": "#fff", "short": lang[:2].upper()})

    css = """
    @keyframes fadeUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
    .mcard { opacity: 0; animation: fadeUp 0.65s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .mcard { animation: none !important; opacity: 1 !important; transform: none !important; } }
    """
    if static:
        css += ".mcard{animation:none!important;opacity:1!important;transform:none!important}"

    lines = textwrap.wrap(moon["description"], width=36)[:3]
    desc_svg = "".join(
        f'<text x="24" y="{85 + i * 17}" fill="{SILVER}" font-family="{SANS}" font-size="12.5">{escape(line)}</text>'
        for i, line in enumerate(lines)
    )

    # Crisp vector star & fork icons
    star_icon = (
        f'<path d="M29,150.5 l1.7,3.4 3.8,0.5 -2.7,2.7 0.6,3.8 -3.4,-1.8 -3.4,1.8 0.6,-3.8 -2.7,-2.7 3.8,-0.5z" fill="{GOLD}"/>'
    )
    fork_icon = (
        f'<g stroke="{MUTED}" stroke-width="1.35" fill="none">'
        f'<circle cx="71" cy="151.5" r="1.8"/><circle cx="78" cy="151.5" r="1.8"/><circle cx="74.5" cy="160" r="1.8"/>'
        f'<path d="M71,153.3 v2.2 c0,1.5 3.5,1.5 3.5,2.7 M78,153.3 v2.2 c0,1.5 -3.5,1.5 -3.5,2.7"/>'
        f'</g>'
    )

    delay = 0.08 * idx
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h}" viewBox="0 0 {total_w} {h}" role="img" aria-label="Moon 0{idx}: {escape(moon["name"])}">',
        f'<style>{css}</style>',
        f'<g transform="translate({offset_x},0)">',
        f'<g class="mcard" style="animation-delay:{delay:.2f}s">',
        card_shell(w, h, 14, f"mbg{idx}", 28, 800 + idx, "80%", "22%", static=static),
        f'<text x="24" y="34" fill="{GOLD}" font-family="{MONO}" font-size="11" font-weight="600" letter-spacing="2.2">MOON 0{idx}</text>',
        # Ringed planet icon in top-right (signature GitSkins Solar System detail)
        f'<ellipse cx="390" cy="34" rx="28" ry="8.5" transform="rotate(-14 390 34)" fill="none" stroke="{SILVER}" stroke-opacity="0.45" stroke-width="1.2"/>',
        lang_badge(lang, 390, 34, r=13.5),
        f'<text x="24" y="62" fill="{INK}" font-family="{SANS}" font-size="18.5" font-weight="700">{escape(moon["name"])}</text>',
        desc_svg,
        moon_schematic(moon["kind"], 292, 68, 118, 76),
        star_icon,
        f'<text x="40" y="160" fill="{SILVER}" font-family="{MONO}" font-size="12">{moon["stars"]}</text>',
        fork_icon,
        f'<text x="85" y="160" fill="{SILVER}" font-family="{MONO}" font-size="12">{moon["forks"]}</text>',
        f'<circle cx="126" cy="156" r="4.5" fill="{meta["color"]}"/>',
        f'<text x="137" y="160" fill="{SILVER}" font-family="{SANS}" font-size="12">{escape(lang)}</text>',
        f'<text x="410" y="160" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="end">{escape(moon["pushed_at"])}</text>',
        '</g></g></svg>',
    ]
    return "".join(parts)


def render_planets(telemetry: dict, static: bool) -> str:
    langs = telemetry["languages"][:6]
    row_h = 34
    top_pad = 64
    h = top_pad + len(langs) * row_h + 20
    w = 880

    css = """
    @keyframes barGrow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
    .bar { transform-box: fill-box; transform-origin: left center; animation: barGrow 0.9s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .bar { animation: none !important; transform: none !important; } }
    """
    if static:
        css += ".bar{animation:none!important;transform:none!important}"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Planets Language Mass">',
        f'<style>{css}</style>',
        card_shell(w, h, 14, "plbg", 60, 912, "30%", "30%", static=static),
        f'<text x="28" y="36" fill="{GOLD}" font-family="{MONO}" font-size="11.5" font-weight="600" letter-spacing="2.4">PLANETS &#183; LANGUAGE MASS</text>',
        f'<text x="{w - 28}" y="36" fill="{MUTED}" font-family="{MONO}" font-size="11" text-anchor="end">across {telemetry["public_repos"]} repositories</text>',
    ]

    bar_x = 228
    bar_max_w = 560
    max_pct = max((l["percent"] for l in langs), default=40.0)

    for idx, lang in enumerate(langs):
        name = lang["name"]
        pct = lang["percent"]
        pct_int = lang["percent_int"]
        meta = LANG_META.get(name, {"color": "#64748b", "text": "#fff", "short": name[:2].upper()})
        ry = top_pad + idx * row_h

        parts.append(lang_badge(name, 38, ry + 11, r=10.5))
        parts.append(f'<text x="58" y="{ry + 16}" fill="{INK}" font-family="{SANS}" font-size="13.5" font-weight="600">{escape(name)}</text>')

        # Track
        parts.append(f'<rect x="{bar_x}" y="{ry + 5}" width="{bar_max_w}" height="12" rx="6" fill="#172033"/>')
        fill_w = max(14.0, (pct / max(max_pct, 1.0)) * bar_max_w * 0.92)
        delay = 0.08 * idx
        parts.append(
            f'<rect class="bar" x="{bar_x}" y="{ry + 5}" width="{fill_w:.1f}" height="12" rx="6" '
            f'fill="{meta["color"]}" style="animation-delay:{delay:.2f}s"/>'
        )
        parts.append(
            f'<text x="{w - 28}" y="{ry + 16}" fill="{SILVER}" font-family="{MONO}" font-size="12.5" text-anchor="end">{pct_int}%</text>'
        )

    parts.append('</svg>')
    return "".join(parts)


def render_orbit_log(contrib: dict, static: bool) -> str:
    w, h = 880, 268
    days = contrib["days"]

    # Cosmic indigo -> luminous periwinkle -> star-gold palette (matches GitSkins Solar System + Avi 53-week grid)
    palette = ["#111827", "#1e3a8a", "#3b5bdb", "#818cf8", "#f5c451"]

    # Organize into Sunday-start columns (53 weeks max)
    import datetime
    grid: list[list[tuple[str, int, int] | None]] = []
    first_dt = datetime.date.fromisoformat(days[0]["date"])
    # Python weekday(): Mon=0..Sun=6 -> Sunday-first row index = (weekday + 1) % 7
    first_row = (first_dt.weekday() + 1) % 7
    col: list[tuple[str, int, int] | None] = [None] * first_row
    for d in days:
        col.append((d["date"], d["count"], max(0, min(4, d["level"]))))
        if len(col) == 7:
            grid.append(col)
            col = []
    if col:
        while len(col) < 7:
            col.append(None)
        grid.append(col)
    if len(grid) > 53:
        grid = grid[-53:]

    # Month markers
    months_seen: set[str] = set()
    month_labels: list[tuple[int, str]] = []
    for ci, column in enumerate(grid):
        for cell in column:
            if cell is None:
                continue
            ym = cell[0][:7]
            if ym not in months_seen:
                months_seen.add(ym)
                dt = datetime.date.fromisoformat(cell[0])
                if ci > 0 or dt.day <= 7:
                    month_labels.append((ci, dt.strftime("%b")))
            break

    pad_x = 28
    left_lbl_w = 28
    grid_x = pad_x + left_lbl_w
    grid_y = 84
    cell = 9.0
    gap = 2.2
    step = cell + gap  # 11.2px -> 53 * 11.2 = 593.6px

    css = """
    @keyframes cellDrop { 0% { opacity: 0; transform: translateY(-5px); } 100% { opacity: 1; transform: translateY(0); } }
    .hc { opacity: 0; animation: cellDrop 0.42s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .hc { animation: none !important; opacity: 1 !important; transform: none !important; } }
    """
    if static:
        css += ".hc{animation:none!important;opacity:1!important;transform:none!important}"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Orbit Log 53 Weeks Contribution Graph">',
        f'<style>{css}</style>',
        card_shell(w, h, 14, "logbg", 72, 1024, "25%", "55%", static=static),
        f'<text x="{pad_x}" y="36" fill="{GOLD}" font-family="{MONO}" font-size="11.5" font-weight="600" letter-spacing="2.4">'
        f'ORBIT LOG &#183; {len(grid)} WEEKS</text>',
        f'<text x="{grid_x + len(grid)*step - gap:.0f}" y="36" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="end">'
        f'{escape(contrib["range"]["start"])} &#8594; {escape(contrib["range"]["end"])}</text>',
    ]

    for ci, mlabel in month_labels:
        mx = grid_x + ci * step
        if mx < grid_x + len(grid) * step - 18:
            parts.append(f'<text x="{mx:.1f}" y="{grid_y - 10}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">{mlabel}</text>')

    for ri, dname in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        dy = grid_y + ri * step + cell * 0.8
        parts.append(f'<text x="{pad_x}" y="{dy:.1f}" fill="{MUTED}" font-family="{MONO}" font-size="9">{dname}</text>')

    for ci, column in enumerate(grid):
        gx = grid_x + ci * step
        for ri, cdata in enumerate(column):
            if cdata is None:
                continue
            date_s, count, lvl = cdata
            gy = grid_y + ri * step
            delay = ci * 0.015 + ri * 0.022
            plural = "s" if count != 1 else ""
            stroke = ' stroke="#1e293b" stroke-width="0.6"' if lvl == 0 else ""
            parts.append(
                f'<rect class="hc" x="{gx:.1f}" y="{gy:.1f}" width="{cell}" height="{cell}" rx="2.2" '
                f'fill="{palette[lvl]}"{stroke} style="animation-delay:{delay:.3f}s">'
                f'<title>{date_s}: {count} contribution{plural}</title></rect>'
            )

    # Legend below heatmap (aligned cleanly inside grid right edge, well clear of divider)
    leg_y = grid_y + 7 * step + 14
    leg_right = grid_x + len(grid) * step - gap - 30
    parts.append(f'<text x="{leg_right - 74:.1f}" y="{leg_y + 8}" fill="{MUTED}" font-family="{MONO}" font-size="9.5" text-anchor="end">Less</text>')
    lx = leg_right - 66
    for col in palette:
        parts.append(f'<rect x="{lx:.1f}" y="{leg_y}" width="9" height="9" rx="2" fill="{col}"/>')
        lx += 11.5
    parts.append(f'<text x="{lx + 4:.1f}" y="{leg_y + 8}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">More</text>')

    # Divider & right telemetry metrics (exact Solar System ORBIT LOG aesthetic)
    div_x = 674
    parts.append(f'<line x1="{div_x}" y1="28" x2="{div_x}" y2="{h - 24}" stroke="{FRAME}" stroke-width="1"/>')

    stats = [
        ("DAYS IN ORBIT", f'{contrib["current_streak"]["length"]} days', GOLD if contrib["current_streak"]["length"] > 0 else INK),
        ("LONGEST ORBIT", f'{contrib["longest_streak"]["length"]} days', INK),
        ("REVOLUTIONS (1Y)", f'{contrib["total_contributions"]:,}', INK),
        ("PEAK DAY", f'{contrib["best_day"]["count"]} ({contrib["best_day"]["date"][5:]})', CYAN),
    ]
    sx = div_x + 24
    sy = 54
    for label, val, val_col in stats:
        parts.append(f'<text x="{sx}" y="{sy}" fill="{MUTED}" font-family="{MONO}" font-size="10" letter-spacing="1.8">{label}</text>')
        parts.append(f'<text x="{sx}" y="{sy + 21}" fill="{val_col}" font-family="{SANS}" font-size="19.5" font-weight="700">{escape(val)}</text>')
        sy += 53

    parts.append('</svg>')
    return "".join(parts)


def write_svg(filename: str, content: str) -> None:
    path = os.path.join(ASSETS, filename)
    os.makedirs(ASSETS, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"wrote {path} ({len(content)} bytes)")


def main() -> None:
    static = bool(os.environ.get("STATIC"))
    telemetry = json.load(open(os.path.join(DATA, "profile_telemetry.json"), encoding="utf-8"))
    contrib = json.load(open(os.path.join(DATA, "contributions.json"), encoding="utf-8"))

    write_svg("solar-orbits.svg", render_orbits(telemetry, contrib, static))
    write_svg("solar-about.svg", render_about_neofetch(telemetry, contrib, static))
    for moon in telemetry["moons"]:
        write_svg(f'moon-0{moon["index"]}.svg', render_moon_card(moon, static))
    write_svg("solar-planets.svg", render_planets(telemetry, static))
    write_svg("solar-log.svg", render_orbit_log(contrib, static))


if __name__ == "__main__":
    main()
