#!/usr/bin/env python3
"""Render the Interstellar Obsidian Glass SVG suite for mahik504.

Generates self-contained animated SVGs in assets/:
  - solar-orbits.svg     (880x600)  Gargantua Sun (GitHub avatar), 6 phase-staggered project
                                     planets, vector emblems, language moons, Kuiper dust belt
  - solar-about.svg      (1020x808) "The Sun" neofetch card matching portrait-ascii.svg scale
  - moon-01..04.svg      (440x214)  Mission-Control animated HUD cards for flagship builds
  - solar-planets.svg    (880x288)  Verified source-code language mass
  - solar-log.svg        (880x272)  53-week Deep-Space Indigo -> Gargantua Gold heatmap
  - solar-rhythm.svg     (880x250)  24h IST polar commit clock & 7-day engineering cadence
  - btn-*.svg            (h=36)     Obsidian glass social/contact buttons for README footer

Supports STATIC=1 for frozen QA snapshots.
"""
from __future__ import annotations

import base64
import datetime
import io
import json
import math
import os
import random
import re
import textwrap
from html import escape
from PIL import Image, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
ASSETS = os.path.join(ROOT, "assets")
DATA = os.path.join(ROOT, "data")

DISPLAY = "'SF Pro Display', 'Segoe UI Variable Display', 'Inter', -apple-system, BlinkMacSystemFont, system-ui, sans-serif"
SANS = "'SF Pro Text', 'Segoe UI Variable Text', 'Inter', -apple-system, BlinkMacSystemFont, system-ui, sans-serif"
MONO = "'Cascadia Mono', 'SF Mono', 'JetBrains Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# Obsidian Glass & Interstellar Palette (refined neutrals + disciplined accents)
BG_DEEP = "#070a12"
BG_MID = "#0b101b"
BG_TOP = "#0e1524"
FRAME = "#1f293d"
INK = "#f1f5f9"        # Primary cool off-white
SILVER = "#94a3b8"     # Secondary slate
MUTED = "#64748b"      # Quiet meta slate
GOLD = "#f3b93f"       # Gargantua Photon Gold
AMBER = "#c86400"      # Accretion Amber
CYAN = "#38bdf8"       # Ice Cyan
INDIGO = "#6366f1"

ORBIT_RADII = [
    (134, 82),
    (182, 108),
    (230, 134),
    (278, 160),
    (326, 186),
    (374, 212),
]

LANG_META = {
    "Python": {"color": "#38bdf8", "grad": ("#7dd3fc", "#0284c7"), "text": "#fff", "short": "PY"},
    "TypeScript": {"color": "#60a5fa", "grad": ("#93c5fd", "#2563eb"), "text": "#fff", "short": "TS"},
    "Go": {"color": "#22d3ee", "grad": ("#67e8f9", "#0891b2"), "text": "#06202a", "short": "GO"},
    "JavaScript": {"color": "#f3b93f", "grad": ("#fde047", "#ca8a04"), "text": "#0f172a", "short": "JS"},
    "HTML/CSS": {"color": "#fb7185", "grad": ("#fda4af", "#e11d48"), "text": "#fff", "short": "WEB"},
    "Shell": {"color": "#34d399", "grad": ("#6ee7b7", "#059669"), "text": "#052e16", "short": "SH"},
}

PLANET_THEMES = {
    "AstroVerse": {"c1": "#bae6fd", "c2": "#0284c7", "c3": "#082f49", "glow": "#38bdf8", "icon": "exoplanet"},
    "limitless-claude": {"c1": "#fef08a", "c2": "#f3b93f", "c3": "#9a3412", "glow": "#f3b93f", "icon": "gateway"},
    "orchestra-workflow": {"c1": "#ddd6fe", "c2": "#6366f1", "c3": "#1e1b4b", "glow": "#818cf8", "icon": "endurance"},
    "XplainAI": {"c1": "#a7f3d0", "c2": "#0d9488", "c3": "#042f2e", "glow": "#34d399", "icon": "prism"},
    "Code-and-Paint": {"c1": "#fecdd3", "c2": "#e11d48", "c3": "#4c0519", "glow": "#fb7185", "icon": "brush"},
    "lyra": {"c1": "#bfdbfe", "c2": "#2563eb", "c3": "#172554", "glow": "#60a5fa", "icon": "tesseract"},
}


def starfield(
    w: int,
    h: int,
    count: int,
    seed: int,
    min_y: int = 12,
    max_y_pad: int = 12,
    twinkle: bool = False,
    glitter: bool = False,
    static: bool = False,
) -> str:
    """Deterministic starfield; delicate 4-point sparkles are reserved for cosmic hero scenes."""
    rng = random.Random(seed)
    out = []
    for idx in range(count):
        x = rng.uniform(16, w - 16)
        y = rng.uniform(min_y, h - max_y_pad)
        r = rng.uniform(0.55, 1.3)
        op = rng.uniform(0.14, 0.56)
        color = "#f8fafc" if idx % 5 else ("#f3b93f" if idx % 3 == 0 else "#bae6fd")

        if glitter and idx % 17 == 0:
            s = rng.uniform(2.8, 4.4)
            d = (
                f"M{x:.1f},{y-s:.1f} L{x+s*0.22:.1f},{y-s*0.22:.1f} L{x+s:.1f},{y:.1f} "
                f"L{x+s*0.22:.1f},{y+s*0.22:.1f} L{x:.1f},{y+s:.1f} L{x-s*0.22:.1f},{y+s*0.22:.1f} "
                f"L{x-s:.1f},{y:.1f} L{x-s*0.22:.1f},{y-s*0.22:.1f} Z"
            )
            if twinkle and not static:
                dur = rng.uniform(3.2, 5.4)
                begin = rng.uniform(0.0, 2.5)
                out.append(
                    f'<path d="{d}" fill="{color}" opacity="{op:.2f}">'
                    f'<animate attributeName="opacity" values="0.16;0.82;0.16" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
                    f'</path>'
                )
            else:
                out.append(f'<path d="{d}" fill="{color}" opacity="{op:.2f}"/>')
        elif twinkle and not static and idx % 10 == 0:
            dur = rng.uniform(3.4, 5.8)
            begin = rng.uniform(0.0, 2.8)
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{color}" opacity="{op:.2f}">'
                f'<animate attributeName="opacity" values="{op:.2f};0.08;{op:.2f}" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
                f'</circle>'
            )
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{color}" opacity="{op:.2f}"/>')
    return "".join(out)


def card_shell(
    w: int,
    h: int,
    rx: int,
    grad_id: str,
    star_count: int,
    seed: int,
    static: bool = False,
    glitter: bool = False,
    twinkle: bool = False,
) -> str:
    """Apple Obsidian Glass card with optical top-left glass sheen and specular hairline rim."""
    return (
        f'<defs>'
        f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{BG_TOP}"/><stop offset="48%" stop-color="{BG_MID}"/><stop offset="100%" stop-color="{BG_DEEP}"/>'
        f'</linearGradient>'
        f'<linearGradient id="{grad_id}_sheen" x1="0" y1="0" x2="0.85" y2="0.75">'
        f'<stop offset="0%" stop-color="#ffffff" stop-opacity="0.042"/>'
        f'<stop offset="38%" stop-color="#bae6fd" stop-opacity="0.012"/>'
        f'<stop offset="70%" stop-color="#ffffff" stop-opacity="0"/>'
        f'</linearGradient>'
        f'<linearGradient id="{grad_id}_rim" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#ffffff" stop-opacity="0.20"/>'
        f'<stop offset="28%" stop-color="#94a3b8" stop-opacity="0.08"/>'
        f'<stop offset="100%" stop-color="#475569" stop-opacity="0.05"/>'
        f'</linearGradient>'
        f'</defs>'
        f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#{grad_id})"/>'
        f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#{grad_id}_sheen)"/>'
        f'{starfield(w, h, star_count, seed, twinkle=twinkle, glitter=glitter, static=static)}'
        f'<rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="{rx}" fill="none" stroke="url(#{grad_id}_rim)" stroke-width="1.2"/>'
    )


def project_emblem(kind: str, cx: float, cy: float, r: float) -> str:
    """Custom crisp vector emblem for each project planet."""
    s = r * 0.56
    if kind == "exoplanet":
        return (
            f'<circle cx="{cx - s*0.18:.1f}" cy="{cy + s*0.08:.1f}" r="{s*0.62:.1f}" fill="none" stroke="#fffdf1" stroke-width="{max(1.2, r*0.1):.1f}"/>'
            f'<circle cx="{cx + s*0.38:.1f}" cy="{cy - s*0.32:.1f}" r="{s*0.26:.1f}" fill="#f3b93f"/>'
            f'<path d="M{cx - s*0.95:.1f},{cy + s*0.35:.1f} Q{cx:.1f},{cy - s*0.35:.1f} {cx + s*0.95:.1f},{cy + s*0.18:.1f}" fill="none" stroke="#fffdf1" stroke-width="{max(1.0, r*0.08):.1f}" stroke-linecap="round"/>'
        )
    if kind == "gateway":
        sw = max(1.2, r * 0.1)
        return (
            f'<circle cx="{cx - s*0.58:.1f}" cy="{cy:.1f}" r="{s*0.26:.1f}" fill="#fffdf1"/>'
            f'<path d="M{cx - s*0.34:.1f},{cy:.1f} L{cx + s*0.48:.1f},{cy - s*0.58:.1f} '
            f'M{cx - s*0.34:.1f},{cy:.1f} L{cx + s*0.62:.1f},{cy:.1f} '
            f'M{cx - s*0.34:.1f},{cy:.1f} L{cx + s*0.48:.1f},{cy + s*0.58:.1f}" '
            f'stroke="#fffdf1" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
            f'<circle cx="{cx + s*0.54:.1f}" cy="{cy - s*0.58:.1f}" r="{s*0.18:.1f}" fill="#fffdf1"/>'
            f'<circle cx="{cx + s*0.66:.1f}" cy="{cy:.1f}" r="{s*0.18:.1f}" fill="#fffdf1"/>'
            f'<circle cx="{cx + s*0.54:.1f}" cy="{cy + s*0.58:.1f}" r="{s*0.18:.1f}" fill="#fffdf1"/>'
        )
    if kind == "endurance":
        sw = max(1.1, r * 0.09)
        pts = []
        for k in range(5):
            a = math.radians(k * 72 - 90)
            px = cx + s * 0.66 * math.cos(a)
            py = cy + s * 0.66 * math.sin(a)
            pts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{s*0.17:.1f}" fill="#fffdf1"/>')
        return (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{s*0.66:.1f}" fill="none" stroke="#fffdf1" stroke-opacity="0.7" stroke-width="{sw:.1f}"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{s*0.24:.1f}" fill="#f3b93f"/>'
            + "".join(pts)
        )
    if kind == "prism":
        sw = max(1.1, r * 0.09)
        p1 = (cx, cy - s * 0.7)
        p2 = (cx - s * 0.65, cy + s * 0.52)
        p3 = (cx + s * 0.65, cy + s * 0.52)
        return (
            f'<polygon points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}" fill="none" stroke="#fffdf1" stroke-width="{sw:.1f}" stroke-linejoin="round"/>'
            f'<line x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{cx:.1f}" y2="{cy + s*0.12:.1f}" stroke="#fffdf1" stroke-width="{sw*0.85:.1f}" stroke-opacity="0.8"/>'
            f'<circle cx="{p1[0]:.1f}" cy="{p1[1]:.1f}" r="{s*0.18:.1f}" fill="#f3b93f"/>'
            f'<circle cx="{p2[0]:.1f}" cy="{p2[1]:.1f}" r="{s*0.16:.1f}" fill="#fffdf1"/>'
            f'<circle cx="{p3[0]:.1f}" cy="{p3[1]:.1f}" r="{s*0.16:.1f}" fill="#fffdf1"/>'
        )
    if kind == "brush":
        sw = max(1.2, r * 0.1)
        return (
            f'<path d="M{cx - s*0.6:.1f},{cy + s*0.48:.1f} Q{cx - s*0.2:.1f},{cy - s*0.58:.1f} {cx + s*0.64:.1f},{cy - s*0.44:.1f}" fill="none" stroke="#fffdf1" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
            f'<polygon points="{cx + s*0.2:.1f},{cy + s*0.1:.1f} {cx + s*0.64:.1f},{cy - s*0.46:.1f} {cx + s*0.44:.1f},{cy + s*0.52:.1f}" fill="#fffdf1" opacity="0.9"/>'
        )
    sw = max(1.1, r * 0.085)
    return (
        f'<polygon points="{cx:.1f},{cy-s*0.72:.1f} {cx+s*0.64:.1f},{cy-s*0.34:.1f} {cx+s*0.64:.1f},{cy+s*0.36:.1f} {cx:.1f},{cy+s*0.74:.1f} {cx-s*0.64:.1f},{cy+s*0.36:.1f} {cx-s*0.64:.1f},{cy-s*0.34:.1f}" '
        f'fill="none" stroke="#fffdf1" stroke-width="{sw:.1f}"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{s*0.26:.1f}" fill="#f3b93f"/>'
    )


def lang_badge(lang: str, cx: float, cy: float, r: float = 10.5) -> str:
    """Clean, consistent language badge anchored along a single row column."""
    meta = LANG_META.get(lang, {"color": "#64748b", "text": "#ffffff", "short": lang[:2].upper()})
    col = meta["color"]
    txt = meta["text"]
    short = meta["short"]

    if lang == "JavaScript":
        inner = (
            f'<rect x="{cx - r*0.72:.1f}" y="{cy - r*0.72:.1f}" width="{r*1.44:.1f}" height="{r*1.44:.1f}" rx="{r*0.30:.1f}" fill="{col}"/>'
            f'<text x="{cx + r*0.04:.1f}" y="{cy + r*0.38:.1f}" fill="{txt}" font-family="{SANS}" font-size="{r*0.92:.1f}" font-weight="600" text-anchor="middle">JS</text>'
        )
    elif lang == "TypeScript":
        inner = (
            f'<rect x="{cx - r*0.72:.1f}" y="{cy - r*0.72:.1f}" width="{r*1.44:.1f}" height="{r*1.44:.1f}" rx="{r*0.30:.1f}" fill="{col}"/>'
            f'<text x="{cx + r*0.04:.1f}" y="{cy + r*0.38:.1f}" fill="{txt}" font-family="{SANS}" font-size="{r*0.90:.1f}" font-weight="600" text-anchor="middle">TS</text>'
        )
    elif lang == "Python":
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#0c2d48"/>'
            f'<path d="M{cx - r*0.42:.1f},{cy - r*0.08:.1f} v-{r*0.34:.1f} q0,-{r*0.24:.1f} {r*0.42:.1f},-{r*0.24:.1f} q{r*0.42:.1f},0 {r*0.42:.1f},{r*0.24:.1f} v{r*0.26:.1f} h-{r*0.56:.1f} v{r*0.14:.1f} h{r*0.62:.1f} q{r*0.18:.1f},0 {r*0.18:.1f},{r*0.28:.1f} q0,{r*0.28:.1f} -{r*0.32:.1f},{r*0.28:.1f}" fill="#38bdf8"/>'
            f'<path d="M{cx + r*0.42:.1f},{cy + r*0.08:.1f} v{r*0.34:.1f} q0,{r*0.24:.1f} -{r*0.42:.1f},{r*0.24:.1f} q-{r*0.42:.1f},0 -{r*0.42:.1f},-{r*0.24:.1f} v-{r*0.26:.1f} h{r*0.56:.1f} v-{r*0.14:.1f} h-{r*0.62:.1f} q-{r*0.18:.1f},0 -{r*0.18:.1f},-{r*0.28:.1f} q0,-{r*0.28:.1f} {r*0.32:.1f},-{r*0.28:.1f}" fill="#f3b93f"/>'
        )
    elif lang == "Go":
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}"/>'
            f'<text x="{cx:.1f}" y="{cy + r*0.32:.1f}" fill="{txt}" font-family="{SANS}" font-size="{r*0.86:.1f}" font-weight="600" text-anchor="middle">GO</text>'
        )
    else:
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}"/>'
            f'<text x="{cx:.1f}" y="{cy + r*0.28:.1f}" fill="{txt}" font-family="{MONO}" font-size="{r*0.68:.1f}" font-weight="600" text-anchor="middle">{escape(short)}</text>'
        )
    return inner


def sun_portrait_b64() -> str:
    """Crop Mahaveer's GitHub profile picture tightly around head/suit/skyline for Gargantua Sun."""
    src = os.path.join(ASSETS, "source-photo.jpg")
    im = Image.open(src).convert("RGB")
    w, h = im.size
    left = int(w * 0.25)
    top = int(h * 0.28)
    side = int(min(w, h) * 0.54)
    crop = im.crop((left, top, min(w, left + side), min(h, top + side))).resize((192, 192), Image.Resampling.LANCZOS)
    crop = ImageEnhance.Brightness(crop).enhance(1.38)
    crop = ImageEnhance.Contrast(crop).enhance(1.18)
    buf = io.BytesIO()
    crop.save(buf, format="JPEG", quality=90, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def kuiper_belt_svg(cx: float, cy: float, static: bool) -> str:
    """Subtle rotating band of micro dust specks between outer orbits for cosmic depth."""
    rng = random.Random(2049)
    dots = []
    for idx in range(44):
        ang = rng.uniform(0, 2 * math.pi)
        rx = rng.uniform(344, 362)
        ry = rx * 0.566
        px = cx + rx * math.cos(ang)
        py = cy + ry * math.sin(ang)
        r = rng.uniform(0.65, 1.35)
        op = rng.uniform(0.14, 0.36)
        col = "#f3b93f" if idx % 5 == 0 else "#94a3b8"
        dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.2f}" fill="{col}" opacity="{op:.2f}"/>')
    if static:
        return f'<g opacity="0.85">{"".join(dots)}</g>'
    return (
        f'<g opacity="0.85">'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx:.0f} {cy:.0f}" to="360 {cx:.0f} {cy:.0f}" dur="180s" repeatCount="indefinite"/>'
        f'{"".join(dots)}</g>'
    )


def render_orbits(telemetry: dict, contrib: dict, static: bool) -> str:
    """Full-scale Interstellar hero: Gargantua lensing Sun, 6 spaced orbits, moons & Kuiper belt."""
    w, h = 880, 550
    cx, cy = 440.0, 278.0
    avatar_b64 = sun_portrait_b64()
    planets = telemetry.get("orbit_planets", [])[:6]
    comets = telemetry.get("comets", [])[:3]

    css = """
    @keyframes cometFade { 0% { opacity: 0; } 10% { opacity: 0.9; } 56% { opacity: 0.85; } 72% { opacity: 0; } 100% { opacity: 0; } }
    @keyframes orbitReveal { from { opacity: 0; } to { opacity: 1; } }
    .comet { opacity: 0; animation: cometFade 12s linear infinite; }
    .planets-layer { opacity: 0; animation: orbitReveal 0.45s ease-out 0.25s forwards; }
    @media (prefers-reduced-motion: reduce) {
      .comet { animation: none !important; opacity: 0.68 !important; }
      .planets-layer { animation: none !important; opacity: 1 !important; }
    }
    """
    if static:
        css = ".comet { opacity: 0.85 !important; } .planets-layer { opacity: 1 !important; }"

    planet_defs = []
    for pname, pt in PLANET_THEMES.items():
        pid = re.sub(r"[^a-z0-9]", "", pname.lower())
        planet_defs.append(
            f'<radialGradient id="pgrad_{pid}" cx="32%" cy="28%" r="72%">'
            f'<stop offset="0%" stop-color="{pt["c1"]}"/>'
            f'<stop offset="55%" stop-color="{pt["c2"]}"/>'
            f'<stop offset="100%" stop-color="{pt["c3"]}"/>'
            f'</radialGradient>'
        )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="Mahaveer Singh Gehlot Solar System">',
        f'<style>{css}</style>',
        card_shell(w, h, 18, "orbitbg", 148, 504, static=static, glitter=True, twinkle=True),
        '<defs>',
        '<radialGradient id="gargantuaCorona" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#fffdf1" stop-opacity="0.54"/>'
        '<stop offset="40%" stop-color="#f3b93f" stop-opacity="0.26"/>'
        '<stop offset="74%" stop-color="#c86400" stop-opacity="0.07"/>'
        '<stop offset="100%" stop-color="#070a12" stop-opacity="0"/>'
        '</radialGradient>',
        '<linearGradient id="accretionArc" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#c86400" stop-opacity="0.06"/>'
        '<stop offset="30%" stop-color="#f3b93f" stop-opacity="0.76"/>'
        '<stop offset="50%" stop-color="#fffdf1" stop-opacity="0.96"/>'
        '<stop offset="70%" stop-color="#f3b93f" stop-opacity="0.76"/>'
        '<stop offset="100%" stop-color="#c86400" stop-opacity="0.06"/>'
        '</linearGradient>',
        f'<clipPath id="sunClip"><circle cx="{cx:.0f}" cy="{cy:.0f}" r="36"/></clipPath>',
        f'<clipPath id="orbitCardClip"><rect width="{w}" height="{h}" rx="18"/></clipPath>',
        '<linearGradient id="cometTailGold" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>'
        '<stop offset="68%" stop-color="#f3b93f" stop-opacity="0.58"/>'
        '<stop offset="100%" stop-color="#fffdf1" stop-opacity="0.95"/>'
        '</linearGradient>',
        '<linearGradient id="cometTailCyan" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#6366f1" stop-opacity="0"/>'
        '<stop offset="68%" stop-color="#38bdf8" stop-opacity="0.60"/>'
        '<stop offset="100%" stop-color="#fffdf1" stop-opacity="0.95"/>'
        '</linearGradient>',
        "".join(planet_defs),
        '</defs>',
    ]

    # Top bar: calm sentence case + crisp tabular telemetry
    parts.append(
        f'<text x="24" y="32" fill="{SILVER}" font-family="{MONO}" font-size="11.5" font-weight="500">'
        f'Solar system &#183; @{escape(telemetry["username"])}</text>'
    )
    parts.append(
        f'<text x="{w - 24}" y="32" fill="{MUTED}" font-family="{MONO}" font-size="11" text-anchor="end">'
        f'<tspan fill="{GOLD}" font-weight="600">{contrib["total_contributions"]:,}</tspan> revolutions'
        f' &#183; {telemetry["total_authored_files"]} authored files &#183; Pune</text>'
    )

    # Subtle distant pulsar beacon tucked cleanly in calm upper-left corner
    parts.append(
        '<g opacity="0.45">'
        '<circle cx="72" cy="82" r="14" fill="none" stroke="#38bdf8" stroke-opacity="0.24" stroke-width="0.7" stroke-dasharray="2 4"/>'
        '<path d="M72,74 L73.2,80.8 L80,82 L73.2,83.2 L72,90 L70.8,83.2 L64,82 L70.8,80.8 Z" fill="#bae6fd"/>'
        '</g>'
    )

    # Concentric elliptical orbit rings with generous spacing
    for idx, (rx, ry) in enumerate(ORBIT_RADII):
        x_start = cx - rx
        col_o = "#38bdf8" if idx % 2 == 0 else "#f3b93f"
        op_o = 0.18 - idx * 0.015
        parts.append(
            f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx}" ry="{ry}" fill="none" '
            f'stroke="{col_o}" stroke-opacity="{op_o:.3f}" stroke-width="1" stroke-dasharray="2.5 6"/>'
        )
        parts.append(
            f'<path id="orbit{idx}" d="M{x_start:.1f},{cy:.1f} '
            f'a{rx},{ry} 0 1,0 {2*rx},0 a{rx},{ry} 0 1,0 {-2*rx},0" fill="none"/>'
        )

    parts.append(kuiper_belt_svg(cx, cy, static))

    # 3 shooting comets strictly inside outer corner voids outside Orbit 5
    parts.append('<g clip-path="url(#orbitCardClip)">')
    comet_tracks = [
        ("M605,52 L842,158", 13.5, -2.0, "cometTailGold", GOLD, 24.1),
        ("M32,424 L220,512", 15.5, -7.5, "cometTailCyan", CYAN, 25.1),
        ("M655,512 L842,424", 17.5, -12.0, "cometTailGold", "#a5b4fc", -25.2),
    ]
    for idx, (cpath, cdur, cbegin, tail_id, head_col, rot) in enumerate(comet_tracks):
        cname = comets[idx]["repo"] if idx < len(comets) else ""
        if static:
            sx, sy, srot = [(746, 114, 24.1), (138, 472, 25.1), (756, 466, -25.2)][idx]
            parts.append(
                f'<g transform="translate({sx},{sy}) rotate({srot})">'
                f'<polygon points="-68,-0.3 0,-2.1 0,2.1 -68,0.3" fill="url(#{tail_id})"/>'
                f'<circle cx="0" cy="0" r="2.8" fill="#fffdf1"/>'
                f'</g>'
            )
            if cname:
                anchor = "end" if sx > 650 else "start"
                tx = sx - 8 if anchor == "end" else sx + 8
                parts.append(f'<text x="{tx}" y="{sy + 14}" fill="{MUTED}" font-family="{MONO}" font-size="9.2" text-anchor="{anchor}">{escape(cname)}</text>')
        else:
            l_anchor = "start" if idx == 1 else "end"
            l_dx = "10" if idx == 1 else "-10"
            parts.append(
                f'<g class="comet" style="animation-duration:{cdur}s;animation-delay:{cbegin}s">'
                f'<g transform="rotate({rot})">'
                f'<polygon points="-68,-0.3 0,-2.1 0,2.1 -68,0.3" fill="url(#{tail_id})"/>'
                f'<circle cx="0" cy="0" r="2.8" fill="#fffdf1"/>'
                f'</g>'
                f'<text x="{l_dx}" y="-7" fill="{SILVER}" opacity="0.82" font-family="{MONO}" font-size="9" text-anchor="{l_anchor}">{escape(cname)}</text>'
                f'<animateMotion dur="{cdur}s" begin="{cbegin}s" repeatCount="indefinite" path="{cpath}"/>'
                f'</g>'
            )
    parts.append('</g>')

    # Center Gargantua Sun + Portrait + Relativistic Lensing Accretion Disk
    if not static:
        parts.append(
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="74" fill="url(#gargantuaCorona)">'
            f'<animate attributeName="r" values="68;80;68" dur="5.2s" repeatCount="indefinite"/>'
            f'</circle>'
        )
        parts.append(
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="45" fill="none" stroke="{GOLD}" stroke-opacity="0.34" stroke-width="1.1" stroke-dasharray="2.5 5">'
            f'<animateTransform attributeName="transform" type="rotate" from="0 {cx:.0f} {cy:.0f}" to="360 {cx:.0f} {cy:.0f}" dur="48s" repeatCount="indefinite"/>'
            f'</circle>'
        )
    else:
        parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="74" fill="url(#gargantuaCorona)"/>')
        parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="45" fill="none" stroke="{GOLD}" stroke-opacity="0.34" stroke-width="1.1" stroke-dasharray="2.5 5"/>')

    parts.append(
        f'<path d="M{cx - 48:.0f},{cy:.0f} a48,40 0 0,1 96,0" fill="none" stroke="{GOLD}" stroke-opacity="0.24" stroke-width="1.3"/>'
    )
    parts.append(
        f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="68" ry="13.5" transform="rotate(-10 {cx:.0f} {cy:.0f})" '
        f'fill="none" stroke="url(#accretionArc)" stroke-width="2.1" opacity="0.88"/>'
    )
    parts.append(
        f'<image href="data:image/jpeg;base64,{avatar_b64}" x="{cx - 36:.0f}" y="{cy - 36:.0f}" width="72" height="72" '
        f'clip-path="url(#sunClip)" preserveAspectRatio="xMidYMid slice"/>'
    )
    parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="36.5" fill="none" stroke="{GOLD}" stroke-width="2"/>')
    parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="38" fill="none" stroke="#ffffff" stroke-opacity="0.24" stroke-width="0.8"/>')

    # Orbiting Project Planets with Crisp Vector Emblems, Moons & Readable Display Labels
    parts.append('<g class="planets-layer">')
    static_fracs = [0.62, 0.14, 0.86, 0.36, 0.74, 0.04]
    for idx, p in enumerate(planets):
        rx, ry = ORBIT_RADII[idx]
        pr = p["radius"]
        repo = p["repo"]
        pt = PLANET_THEMES.get(repo, {"c1": "#bae6fd", "c2": p["color"], "c3": "#0f172a", "glow": p["color"], "icon": "exoplanet"})
        pid = re.sub(r"[^a-z0-9]", "", repo.lower())
        moons = p["moons"][:3]
        moon_tags = " \u00b7 ".join(LANG_META.get(m, {"short": m[:2].upper()})["short"] for m in moons)

        planet_body = []
        planet_body.append(f'<circle r="{pr + 5:.1f}" fill="{pt["glow"]}" opacity="0.14"/>')
        if p.get("ring"):
            planet_body.append(
                f'<ellipse rx="{pr + 9.5:.1f}" ry="{pr * 0.33:.1f}" transform="rotate(-15)" '
                f'fill="none" stroke="{pt["c1"]}" stroke-opacity="0.52" stroke-width="1.2"/>'
            )
        planet_body.append(f'<circle r="{pr:.1f}" fill="url(#pgrad_{pid})"/>')
        planet_body.append(f'<circle r="{pr:.1f}" fill="none" stroke="#ffffff" stroke-opacity="0.22" stroke-width="0.8"/>')
        planet_body.append(project_emblem(pt["icon"], 0.0, 0.0, pr))

        for m_i, m_lang in enumerate(moons):
            m_meta = LANG_META.get(m_lang, {"color": "#e2e8f0"})
            m_dist = pr + 8.0 + m_i * 5.6
            m_dur = 4.2 + m_i * 2.5
            m_angle = m_i * 120
            if static:
                rad_m = math.radians(m_angle)
                mx = m_dist * math.cos(rad_m)
                my = m_dist * math.sin(rad_m)
                planet_body.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="3.0" fill="{m_meta["color"]}" stroke="#070a12" stroke-width="0.7"/>')
            else:
                planet_body.append(
                    f'<g>'
                    f'<animateTransform attributeName="transform" type="rotate" from="{m_angle}" to="{m_angle + 360}" dur="{m_dur:.1f}s" repeatCount="indefinite"/>'
                    f'<circle cx="{m_dist:.1f}" cy="0" r="3.0" fill="{m_meta["color"]}" stroke="#070a12" stroke-width="0.7"/>'
                    f'</g>'
                )

        lbl_w = max(60.0, len(p["label"]) * 6.8 + 14.0)
        lbl_y = pr + 7.0
        planet_body.append(f'<rect x="{-lbl_w/2:.1f}" y="{lbl_y:.1f}" width="{lbl_w:.1f}" height="23" rx="5.5" fill="#070a12" fill-opacity="0.76"/>')
        planet_body.append(
            f'<text y="{lbl_y + 12:.1f}" fill="{INK}" font-family="{DISPLAY}" font-size="11.5" font-weight="600" '
            f'letter-spacing="-0.15" text-anchor="middle">{escape(p["label"])}</text>'
        )
        planet_body.append(
            f'<text y="{lbl_y + 21:.1f}" fill="{MUTED}" font-family="{MONO}" font-size="8.6" '
            f'text-anchor="middle">{escape(moon_tags)}</text>'
        )

        if static:
            fr = static_fracs[idx % len(static_fracs)]
            th = math.pi - 2 * math.pi * fr
            px = cx + rx * math.cos(th)
            py = cy + ry * math.sin(th)
            parts.append(f'<g transform="translate({px:.1f},{py:.1f})">{"".join(planet_body)}</g>')
        else:
            parts.append(
                f'<g>{"".join(planet_body)}'
                f'<animateMotion dur="{p["dur"]:.1f}s" begin="{p["begin"]:.2f}s" repeatCount="indefinite">'
                f'<mpath href="#orbit{idx}" xlink:href="#orbit{idx}"/>'
                f'</animateMotion></g>'
            )

    parts.append('</g>')

    # Quiet bottom signature + compact flush-right language dot key (no AI formula legend)
    parts.append(f'<text x="24" y="{h - 16}" fill="{MUTED}" font-family="{MONO}" font-size="10">github.com/{escape(telemetry["username"])}</text>')
    key_items = [("PY", "#38bdf8"), ("TS", "#60a5fa"), ("GO", "#22d3ee"), ("JS", "#f3b93f"), ("WEB", "#fb7185")]
    kx = w - 24 - (len(key_items) - 1) * 42 - 18
    for klabel, kcol in key_items:
        parts.append(f'<circle cx="{kx}" cy="{h - 19.5}" r="3" fill="{kcol}"/>')
        parts.append(f'<text x="{kx + 6.5}" y="{h - 16}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">{klabel}</text>')
        kx += 42
    parts.append('</svg>')
    return "".join(parts)


def render_about_neofetch(telemetry: dict, contrib: dict, static: bool) -> str:
    """Obsidian Glass Neofetch card ('The Sun') matching portrait-ascii.svg height & corner scale."""
    gap_l = 10
    w = 1010
    total_w = w + gap_l
    h = 808
    titlebar_h = 48
    status_h = 48
    pad_x = 44

    css = """
    @keyframes rowIn { from { opacity: 0; transform: translateX(10px); } to { opacity: 1; transform: translateX(0); } }
    .ln { opacity: 0; animation: rowIn 0.50s cubic-bezier(.2,.8,.2,1) both; transform-box: fill-box; }
    @media (prefers-reduced-motion: reduce) {
      .ln { animation: none !important; opacity: 1 !important; transform: none !important; }
    }
    """
    if static:
        css += ".ln{animation:none!important;opacity:1!important;transform:none!important}"

    cur_s = contrib["current_streak"]["length"]
    long_s = contrib["longest_streak"]["length"]
    best = contrib["best_day"]
    cadence = telemetry.get("cadence", {})
    peak_hr = cadence.get("peak_hour_ist", 0)

    rows = [
        ("Building", "Limitless Claude v8.5  \u00b7  Orchestra v5.5"),
        ("Research", "AstroVerse (EvoMoE)  \u00b7  XplainAI (EGI 2.0)"),
        ("Studios", "Code&Paint  \u00b7  Code&Colors  \u00b7  LYRA"),
        ("Core", "Python  \u00b7  TypeScript  \u00b7  Go  \u00b7  JavaScript"),
        ("Cadence", f'Peak {peak_hr:02d}:00 IST  \u00b7  {contrib["active_days"]} active days (1y)'),
        ("Codebase", f'{telemetry["public_repos"]} public repos  \u00b7  {telemetry["total_authored_files"]} source files'),
        ("Streak", f'{cur_s}d active  \u00b7  {long_s}d longest  \u00b7  best {best["count"]} ({best["date"]})'),
    ]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h}" viewBox="0 0 {total_w} {h}" role="img" aria-label="The Sun Neofetch Profile">',
        f'<style>{css}</style>',
        f'<g transform="translate({gap_l},0)">',
        card_shell(w, h, 20, "aboutbg", 32, 709, static=static),
        f'<line x1="0" y1="{titlebar_h}" x2="{w}" y2="{titlebar_h}" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>',
    ]

    for i, dotcol in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        parts.append(f'<circle cx="{32 + i*26}" cy="{titlebar_h/2}" r="7.5" fill="{dotcol}"/>')
    parts.append(
        f'<text x="{w/2}" y="{titlebar_h/2 + 6}" fill="{SILVER}" font-family="{MONO}" '
        f'font-size="18" text-anchor="middle">mahik504@cosmos:~$ neofetch --sun</text>'
    )

    y = 104
    parts.append(
        f'<g class="ln" style="animation-delay:0.05s">'
        f'<text x="{pad_x}" y="{y}" fill="{GOLD}" font-family="{MONO}" font-size="18" font-weight="600" letter-spacing="0.6">The Sun &#183; @mahik504</text>'
        f'</g>'
    )
    y += 54
    parts.append(
        f'<g class="ln" style="animation-delay:0.12s">'
        f'<text x="{pad_x}" y="{y}" fill="{INK}" font-family="{DISPLAY}" font-size="44" font-weight="600" letter-spacing="-0.6">{escape(telemetry["name"])}</text>'
        f'</g>'
    )
    y += 40
    parts.append(
        f'<g class="ln" style="animation-delay:0.19s">'
        f'<text x="{pad_x}" y="{y}" fill="{SILVER}" font-family="{SANS}" font-size="21">AI Engineer &amp; CS undergrad in Pune. Building explainable</text>'
        f'</g>'
    )
    y += 30
    parts.append(
        f'<g class="ln" style="animation-delay:0.24s">'
        f'<text x="{pad_x}" y="{y}" fill="{SILVER}" font-family="{SANS}" font-size="21">ML systems, multi-provider agent runtimes, and open tools.</text>'
        f'</g>'
    )
    y += 28
    parts.append(f'<line x1="{pad_x}" y1="{y}" x2="{w - pad_x}" y2="{y}" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1"/>')

    y += 48
    label_x = pad_x
    val_x = pad_x + 156
    for idx, (key, val) in enumerate(rows):
        delay = 0.28 + idx * 0.07
        parts.append(
            f'<g class="ln" style="animation-delay:{delay:.2f}s">'
            f'<text x="{label_x}" y="{y}" fill="{GOLD}" font-family="{MONO}" font-size="19" font-weight="500">{escape(key)}</text>'
            f'<text x="{val_x}" y="{y}" fill="{INK}" font-family="{MONO}" font-size="19">{escape(val)}</text>'
            f'</g>'
        )
        y += 50

    pills = [
        ("AI Engineer", GOLD),
        ("MIT-WPU Pune", SILVER),
        ("ML & Systems", CYAN),
    ]
    px_cursor = pad_x
    pill_y = h - status_h - 54
    for i, (plabel, pfg) in enumerate(pills):
        pw = len(plabel) * 11.2 + 32
        delay = 0.80 + i * 0.06
        parts.append(
            f'<g class="ln" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{px_cursor:.0f}" y="{pill_y}" width="{pw:.0f}" height="32" rx="8" fill="#ffffff" fill-opacity="0.04" stroke="#ffffff" stroke-opacity="0.10" stroke-width="1"/>'
            f'<text x="{px_cursor + pw/2:.0f}" y="{pill_y + 21}" fill="{pfg}" font-family="{MONO}" font-size="15" font-weight="500" text-anchor="middle">{escape(plabel)}</text>'
            f'</g>'
        )
        px_cursor += pw + 12

    status_line_y = h - status_h
    status_y = status_line_y + 31
    parts.append(f'<line x1="0" y1="{status_line_y}" x2="{w}" y2="{status_line_y}" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>')
    parts.append(
        f'<circle cx="{pad_x + 7}" cy="{status_line_y + status_h/2}" r="5" fill="#22c55e"/>'
        f'<text x="{pad_x + 22}" y="{status_y}" fill="{MUTED}" font-family="{MONO}" font-size="18.5">'
        f'status: <tspan fill="{SILVER}">building in public</tspan></text>'
    )
    parts.append(
        f'<text x="{w - pad_x}" y="{status_y}" fill="{MUTED}" font-family="{MONO}" font-size="18" text-anchor="end">'
        f'Pune &#183; IST (UTC+5:30)</text>'
    )

    parts.append('</g></svg>')
    return "".join(parts)


def hud_schematic(kind: str, x: float, y: float, w: float, h: float, static: bool) -> str:
    """Mission-control animated SVG telemetry inside an Obsidian Glass inset panel."""
    bg = (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#060911" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1"/>'
        f'<line x1="{x}" y1="{y+18}" x2="{x+w}" y2="{y+18}" stroke="#ffffff" stroke-opacity="0.06" stroke-width="0.8"/>'
    )
    grid = (
        f'<line x1="{x+w*0.33:.1f}" y1="{y+18}" x2="{x+w*0.33:.1f}" y2="{y+h-16}" stroke="#ffffff" stroke-opacity="0.035" stroke-width="0.7" stroke-dasharray="2 3"/>'
        f'<line x1="{x+w*0.66:.1f}" y1="{y+18}" x2="{x+w*0.66:.1f}" y2="{y+h-16}" stroke="#ffffff" stroke-opacity="0.035" stroke-width="0.7" stroke-dasharray="2 3"/>'
        f'<line x1="{x+6}" y1="{y+h*0.52:.1f}" x2="{x+w-6}" y2="{y+h*0.52:.1f}" stroke="#ffffff" stroke-opacity="0.035" stroke-width="0.7" stroke-dasharray="2 3"/>'
    )

    if kind == "evomoe":
        sx, sy = x + w * 0.5, y + 33
        hdr = (
            f'<text x="{x+7}" y="{y+12.5}" fill="{CYAN}" font-family="{MONO}" font-size="6.8">TIC &#183; PDCSAP</text>'
            f'<text x="{x+w-7}" y="{y+12.5}" fill="{MUTED}" font-family="{MONO}" font-size="6.6" text-anchor="end">1.48M params</text>'
        )
        star = (
            f'<circle cx="{sx}" cy="{sy}" r="11" fill="{GOLD}" opacity="0.14"/>'
            f'<circle cx="{sx}" cy="{sy}" r="7.5" fill="{GOLD}" opacity="0.92">'
            + ("" if static else '<animate attributeName="opacity" values="0.95;0.95;0.7;0.95;0.95" keyTimes="0;0.35;0.5;0.65;1" dur="4.5s" repeatCount="indefinite"/>')
            + '</circle>'
        )
        transit_dot = (
            f'<circle cx="{sx}" cy="{sy}" r="2.8" fill="#060911" stroke="{CYAN}" stroke-width="0.95"/>'
            if static
            else f'<circle cy="{sy}" r="2.8" fill="#060911" stroke="{CYAN}" stroke-width="0.95">'
                 f'<animate attributeName="cx" values="{sx-34};{sx+34};{sx-34}" dur="4.5s" repeatCount="indefinite"/>'
                 f'</circle>'
        )
        scatter_pts = [(12, 54), (24, 52), (35, 55), (46, 53), (58, 56), (69, 68), (79, 73), (90, 67), (102, 55), (114, 53), (128, 55), (144, 53)]
        dots = "".join(f'<circle cx="{x+dx}" cy="{y+dy}" r="1.1" fill="#64748b" opacity="0.7"/>' for dx, dy in scatter_pts)
        curve = (
            f'<path d="M{x+8},{y+54} L{x+56},{y+54} Q{x+64},{y+54} {x+69},{y+68} Q{x+79},{y+77} {x+89},{y+68} Q{x+94},{y+54} {x+102},{y+54} L{x+w-8},{y+54}" '
            f'fill="none" stroke="{CYAN}" stroke-width="1.8" stroke-linecap="round"/>'
        )
        nadir = f'<circle cx="{x+79}" cy="{y+73}" r="2.4" fill="{GOLD}"/>'
        exps = [("CNN", 22, "#38bdf8"), ("TRF", 28, "#818cf8"), ("PHY", 19, GOLD)]
        ebars = ""
        bx = x + 10
        for elabel, bw, ecol in exps:
            anim = "" if static else f'<animate attributeName="width" values="{bw*0.7:.0f};{bw};{bw*0.85:.0f};{bw*0.7:.0f}" dur="3.4s" repeatCount="indefinite"/>'
            ebars += (
                f'<rect x="{bx}" y="{y+87}" width="28" height="4.5" rx="2" fill="#111827"/>'
                f'<rect x="{bx}" y="{y+87}" width="{bw}" height="4.5" rx="2" fill="{ecol}">{anim}</rect>'
                f'<text x="{bx+14}" y="{y+102}" fill="{SILVER}" font-family="{MONO}" font-size="6.4" text-anchor="middle">{elabel}</text>'
            )
            bx += 34
        gate = (
            f'<rect x="{x+w-44}" y="{y+84}" width="36" height="17" rx="4" fill="#172554" stroke="{GOLD}" stroke-width="0.8"/>'
            f'<text x="{x+w-26}" y="{y+95.5}" fill="{GOLD}" font-family="{MONO}" font-size="6.8" font-weight="600" text-anchor="middle">MoE &#963;</text>'
        )
        return bg + grid + hdr + star + transit_dot + dots + curve + nadir + ebars + gate

    if kind == "omniroute":
        hdr = (
            f'<text x="{x+7}" y="{y+12.5}" fill="{GOLD}" font-family="{MONO}" font-size="6.8">OmniRoute :20128</text>'
            f'<text x="{x+w-7}" y="{y+12.5}" fill="{CYAN}" font-family="{MONO}" font-size="6.6" text-anchor="end">6 tiers</text>'
        )
        gx, gy = x + 28, y + 54
        tiers = [
            (x + 118, y + 32, GOLD, "T1 Pro", True),
            (x + 122, y + 54, "#ef4444", "T2 429", False),
            (x + 118, y + 76, CYAN, "T3 Fast", True),
        ]
        paths = ""
        for idx, (nx, ny, ncol, tname, ok) in enumerate(tiers):
            dash = ' stroke-dasharray="2.5 2.5"' if not ok else ""
            scol = "#ef4444" if not ok else CYAN
            paths += f'<path d="M{gx},{gy} C{gx+36},{gy} {nx-38},{ny} {nx},{ny}" fill="none" stroke="{scol}" stroke-opacity="{0.48 if not ok else 0.78}" stroke-width="1.3"{dash}/>'
            paths += f'<circle cx="{nx}" cy="{ny}" r="4.0" fill="{ncol}"/>'
            paths += f'<text x="{nx+7}" y="{ny+2.5}" fill="{SILVER if ok else "#fca5a5"}" font-family="{MONO}" font-size="6.4">{tname}</text>'
        paths += f'<path d="M{x+122},{y+59} Q{x+133},{y+68} {x+123},{y+75}" fill="none" stroke="{GOLD}" stroke-width="1.3" stroke-dasharray="2 2"/>'
        tracers = ""
        if not static:
            tracers = (
                f'<circle r="2.6" fill="{GOLD}">'
                f'<animateMotion dur="2.1s" repeatCount="indefinite" path="M{gx},{gy} C{gx+36},{gy} {x+80},{y+32} {x+118},{y+32}"/>'
                f'</circle>'
                f'<circle r="2.4" fill="{CYAN}">'
                f'<animateMotion dur="2.1s" begin="-1.0s" repeatCount="indefinite" path="M{gx},{gy} C{gx+36},{gy} {x+80},{y+76} {x+118},{y+76}"/>'
                f'</circle>'
            )
        spark = (
            f'<polyline points="{x+10},{y+100} {x+24},{y+96} {x+36},{y+102} {x+50},{y+93} {x+64},{y+98} {x+78},{y+94}" fill="none" stroke="#34d399" stroke-width="1.2"/>'
            f'<text x="{x+w-7}" y="{y+102}" fill="{MUTED}" font-family="{MONO}" font-size="6.6" text-anchor="end">failover &lt;350ms</text>'
        )
        return (
            bg + grid + hdr + paths + tracers
            + f'<circle cx="{gx}" cy="{gy}" r="8.5" fill="{GOLD}" opacity="0.16"/>'
            + f'<circle cx="{gx}" cy="{gy}" r="5.8" fill="{GOLD}"/>'
            + f'<text x="{gx}" y="{gy+16}" fill="{SILVER}" font-family="{MONO}" font-size="6.4" text-anchor="middle">Gateway</text>'
            + spark
        )

    if kind == "controlplane":
        hdr = (
            f'<text x="{x+7}" y="{y+12.5}" fill="#a5b4fc" font-family="{MONO}" font-size="6.8">Orchestra v5.5</text>'
            f'<text x="{x+w-7}" y="{y+12.5}" fill="{GOLD}" font-family="{MONO}" font-size="6.6" text-anchor="end">SHA256 sync</text>'
        )
        hx, hy = x + w * 0.5, y + 60
        rot_ring = (
            f'<circle cx="{hx}" cy="{hy}" r="28" fill="none" stroke="#6366f1" stroke-opacity="0.42" stroke-width="1" stroke-dasharray="3 4">'
            + ("" if static else f'<animateTransform attributeName="transform" type="rotate" from="0 {hx} {hy}" to="360 {hx} {hy}" dur="16s" repeatCount="indefinite"/>')
            + '</circle>'
        )
        hosts = [(-50, -18, "CUR", 0.0), (50, -18, "CLD", 0.4), (-50, 20, "AGY", 0.8), (50, 20, "CDX", 1.2), (0, -30, "JCD", 1.6)]
        spokes = ""
        for dx, dy, hcode, dly in hosts:
            tx, ty = hx + dx, hy + dy
            spokes += f'<line x1="{hx}" y1="{hy}" x2="{tx}" y2="{ty}" stroke="#6366f1" stroke-width="1.2" stroke-opacity="0.68"/>'
            spokes += f'<rect x="{tx-13}" y="{ty-7.5}" width="26" height="15" rx="3.5" fill="#0f172a" stroke="#818cf8" stroke-width="0.8"/>'
            spokes += f'<text x="{tx-2}" y="{ty+2.3}" fill="{INK}" font-family="{MONO}" font-size="6.3" font-weight="600" text-anchor="middle">{hcode}</text>'
            led_anim = "" if static else f'<animate attributeName="opacity" values="0.35;0.95;0.35" dur="2.4s" begin="{dly}s" repeatCount="indefinite"/>'
            spokes += f'<circle cx="{tx+9}" cy="{ty-3}" r="1.4" fill="#34d399">{led_anim}</circle>'
        ripple = ""
        if not static:
            ripple = (
                f'<circle cx="{hx}" cy="{hy}" r="8" fill="none" stroke="{GOLD}" stroke-width="1.2">'
                f'<animate attributeName="r" values="8;34" dur="2.8s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.80;0" dur="2.8s" repeatCount="indefinite"/>'
                f'</circle>'
            )
        ftr = f'<text x="{x+w/2}" y="{y+105}" fill="{MUTED}" font-family="{MONO}" font-size="6.5" text-anchor="middle">1 contract &#8594; 5 IDE adapters</text>'
        return (
            bg + grid + hdr + rot_ring + spokes + ripple
            + f'<circle cx="{hx}" cy="{hy}" r="8.5" fill="{GOLD}" opacity="0.18"/>'
            + f'<circle cx="{hx}" cy="{hy}" r="6.5" fill="{GOLD}"/>'
            + ftr
        )

    hdr = (
        f'<text x="{x+7}" y="{y+12.5}" fill="#34d399" font-family="{MONO}" font-size="6.8">EGI 2.0 &#183; 97.6%</text>'
        f'<text x="{x+w-7}" y="{y+12.5}" fill="{MUTED}" font-family="{MONO}" font-size="6.6" text-anchor="end">3D graph</text>'
    )
    doc = (
        f'<rect x="{x+10}" y="{y+30}" width="30" height="42" rx="3" fill="#0b1325" stroke="#ffffff" stroke-opacity="0.12" stroke-width="0.8"/>'
        f'<rect x="{x+14}" y="{y+36}" width="22" height="4" rx="1" fill="#34d399" opacity="0.6"/>'
        f'<rect x="{x+14}" y="{y+44}" width="18" height="4" rx="1" fill="{CYAN}" opacity="0.5"/>'
        f'<rect x="{x+14}" y="{y+52}" width="22" height="4" rx="1" fill="{GOLD}" opacity="0.7"/>'
        f'<rect x="{x+14}" y="{y+60}" width="15" height="4" rx="1" fill="#34d399" opacity="0.45"/>'
    )
    scan_y = y + 52
    laser = (
        f'<line x1="{x+9}" y1="{scan_y}" x2="{x+41}" y2="{scan_y}" stroke="{GOLD}" stroke-width="1.2"/>'
        if static
        else f'<line x1="{x+9}" x2="{x+41}" y1="{y+32}" y2="{y+32}" stroke="{GOLD}" stroke-width="1.3">'
             f'<animate attributeName="y1" values="{y+32};{y+69};{y+32}" dur="3.0s" repeatCount="indefinite"/>'
             f'<animate attributeName="y2" values="{y+32};{y+69};{y+32}" dur="3.0s" repeatCount="indefinite"/>'
             f'</line>'
    )
    pts = [(x + 62, y + 68), (x + 86, y + 36), (x + 114, y + 52), (x + 140, y + 34), (x + 134, y + 76), (x + 92, y + 80)]
    edges = [(0, 1), (1, 2), (2, 3), (2, 4), (0, 5), (5, 2), (1, 3)]
    el = "".join(
        f'<line x1="{pts[a][0]}" y1="{pts[a][1]}" x2="{pts[b][0]}" y2="{pts[b][1]}" stroke="#34d399" stroke-opacity="0.52" stroke-width="1.2"/>'
        for a, b in edges
    )
    beam = f'<line x1="{x+40}" y1="{y+52}" x2="{pts[0][0]}" y2="{pts[0][1]}" stroke="{GOLD}" stroke-dasharray="2 2" stroke-width="1"/>'
    nl = "".join(
        f'<circle cx="{px}" cy="{py}" r="{4.8 if i == 2 else 3.2}" fill="{GOLD if i in (1,2) else "#34d399"}"/>'
        for i, (px, py) in enumerate(pts)
    )
    pulse_g = ""
    if not static:
        pulse_g = (
            f'<circle cx="{pts[2][0]}" cy="{pts[2][1]}" r="5" fill="none" stroke="#34d399" stroke-width="1.2">'
            f'<animate attributeName="r" values="5;19" dur="2.5s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.88;0" dur="2.5s" repeatCount="indefinite"/>'
            f'</circle>'
        )
    ftr = f'<text x="{x+w/2}" y="{y+105}" fill="{MUTED}" font-family="{MONO}" font-size="6.5" text-anchor="middle">chunks &#8594; claims &#8594; verified graph</text>'
    return bg + grid + hdr + doc + laser + beam + el + nl + pulse_g + ftr


def render_moon_card(moon: dict, static: bool) -> str:
    """Flagship project card with Obsidian Glass chrome, schematic HUD, and aligned metadata."""
    w, h = 434, 214
    idx = moon["index"]
    total_w = 440
    offset_x = 6 if idx % 2 == 0 else 0
    offset_y = 6 if idx >= 3 else 0
    total_h = h + offset_y
    lang = moon["language"]
    repo = moon["name"]
    pt = PLANET_THEMES.get(repo, {"c1": "#bae6fd", "c2": "#38bdf8", "c3": "#0f172a", "glow": "#38bdf8", "icon": "exoplanet"})
    lmeta = LANG_META.get(lang, {"color": "#64748b"})

    css = """
    @keyframes fadeUp { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }
    .mcard { opacity: 0; animation: fadeUp 0.55s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .mcard { animation: none !important; opacity: 1 !important; transform: none !important; } }
    """
    if static:
        css += ".mcard{animation:none!important;opacity:1!important;transform:none!important}"

    lines = textwrap.wrap(moon["description"], width=34)[:4]
    desc_svg = "".join(
        f'<text x="24" y="{88 + i * 17.5}" fill="{SILVER}" font-family="{SANS}" font-size="12.2">{escape(line)}</text>'
        for i, line in enumerate(lines)
    )

    star_icon = f'<path d="M29,179.5 l1.6,3.2 3.6,0.5 -2.6,2.5 0.6,3.6 -3.2,-1.7 -3.2,1.7 0.6,-3.6 -2.6,-2.5 3.6,-0.5z" fill="{GOLD}"/>'
    fork_icon = (
        f'<g stroke="{MUTED}" stroke-width="1.3" fill="none">'
        f'<circle cx="71" cy="180.5" r="1.7"/><circle cx="78" cy="180.5" r="1.7"/><circle cx="74.5" cy="189" r="1.7"/>'
        f'<path d="M71,182.2 v2.1 c0,1.4 3.5,1.4 3.5,2.6 M78,182.2 v2.1 c0,1.4 -3.5,1.4 -3.5,2.6"/>'
        f'</g>'
    )

    delay = 0.06 * idx
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}" role="img" aria-label="Planet 0{idx}: {escape(repo)}">',
        f'<style>{css}</style>',
        f'<defs>'
        f'<radialGradient id="mp{idx}" cx="32%" cy="28%" r="72%">'
        f'<stop offset="0%" stop-color="{pt["c1"]}"/><stop offset="55%" stop-color="{pt["c2"]}"/><stop offset="100%" stop-color="{pt["c3"]}"/>'
        f'</radialGradient></defs>',
        f'<g transform="translate({offset_x},{offset_y})">',
        f'<g class="mcard" style="animation-delay:{delay:.2f}s">',
        card_shell(w, h, 18, f"mbg{idx}", 20, 800 + idx, static=static),
        f'<text x="24" y="34" fill="{GOLD}" font-family="{MONO}" font-size="11.5" font-weight="600" letter-spacing="0.4">Planet 0{idx}</text>',
        f'<ellipse cx="392" cy="32" rx="24" ry="7.2" transform="rotate(-14 392 32)" fill="none" stroke="{pt["c1"]}" stroke-opacity="0.44" stroke-width="1.1"/>',
        f'<circle cx="392" cy="32" r="13" fill="url(#mp{idx})"/>',
        project_emblem(pt["icon"], 392.0, 32.0, 13.0),
        f'<text x="24" y="60" fill="{INK}" font-family="{DISPLAY}" font-size="18.5" font-weight="600" letter-spacing="-0.25">{escape(repo)}</text>',
        desc_svg,
        hud_schematic(moon["kind"], 254, 62, 158, 112, static=static),
        star_icon,
        f'<text x="40" y="189" fill="{SILVER}" font-family="{MONO}" font-size="12">{moon["stars"]}</text>',
        fork_icon,
        f'<text x="85" y="189" fill="{SILVER}" font-family="{MONO}" font-size="12">{moon["forks"]}</text>',
        f'<circle cx="126" cy="185" r="4.2" fill="{lmeta["color"]}"/>',
        f'<text x="137" y="189" fill="{SILVER}" font-family="{SANS}" font-size="12">{escape(lang)}</text>',
        f'<text x="412" y="189" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="end">{escape(moon["pushed_at"])}</text>',
        '</g></g></svg>',
    ]
    return "".join(parts)


def render_planets(telemetry: dict, static: bool) -> str:
    """Verified authored codebase breakdown on an Obsidian Glass panel."""
    langs = telemetry["languages"][:6]
    row_h = 34
    top_pad = 64
    h = top_pad + len(langs) * row_h + 24
    w = 880

    css = """
    @keyframes barGrow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
    .bar { transform-box: fill-box; transform-origin: left center; animation: barGrow 0.85s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .bar { animation: none !important; transform: none !important; } }
    """
    if static:
        css += ".bar{animation:none!important;transform:none!important}"

    grad_defs = []
    for idx, lang in enumerate(langs):
        m = LANG_META.get(lang["name"], {"grad": ("#94a3b8", "#475569")})
        g0, g1 = m.get("grad", ("#94a3b8", "#475569"))
        grad_defs.append(
            f'<linearGradient id="lbar{idx}" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0%" stop-color="{g1}"/><stop offset="100%" stop-color="{g0}"/>'
            f'</linearGradient>'
        )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Verified Source Code Mass">',
        f'<style>{css}</style>',
        card_shell(w, h, 18, "plbg", 36, 912, static=static),
        f'<defs>{"".join(grad_defs)}</defs>',
        f'<text x="24" y="36" fill="{GOLD}" font-family="{MONO}" font-size="12" font-weight="600" letter-spacing="0.4">Codebase mass</text>',
        f'<text x="{w - 24}" y="36" fill="{MUTED}" font-family="{MONO}" font-size="11" text-anchor="end">{telemetry["total_authored_files"]} authored files &#183; {telemetry["public_repos"]} repos</text>',
    ]

    bar_x = 224
    bar_max_w = 512
    max_pct = max((l["percent"] for l in langs), default=30.0)

    for idx, lang in enumerate(langs):
        name = lang["name"]
        pct = lang["percent"]
        pct_int = lang["percent_int"]
        files = lang.get("files", 0)
        ry = top_pad + idx * row_h

        parts.append(lang_badge(name, 34, ry + 11, r=10.5))
        parts.append(f'<text x="54" y="{ry + 15.5}" fill="{INK}" font-family="{SANS}" font-size="13.5" font-weight="500">{escape(name)}</text>')
        parts.append(f'<rect x="{bar_x}" y="{ry + 6}" width="{bar_max_w}" height="10" rx="5" fill="#060911" stroke="#ffffff" stroke-opacity="0.06" stroke-width="0.8"/>')
        fill_w = max(14.0, (pct / max(max_pct, 1.0)) * bar_max_w * 0.90)
        delay = 0.06 * idx
        parts.append(
            f'<rect class="bar" x="{bar_x}" y="{ry + 6}" width="{fill_w:.1f}" height="10" rx="5" '
            f'fill="url(#lbar{idx})" style="animation-delay:{delay:.2f}s"/>'
        )
        parts.append(f'<text x="{w - 76}" y="{ry + 15.5}" fill="{MUTED}" font-family="{MONO}" font-size="11" text-anchor="end">{files} files</text>')
        parts.append(f'<text x="{w - 24}" y="{ry + 15.5}" fill="{SILVER}" font-family="{MONO}" font-size="12.5" font-weight="600" text-anchor="end">{pct_int}%</text>')

    parts.append('</svg>')
    return "".join(parts)


def build_contrib_grid(days: list[dict]) -> list[list[tuple[str, int, int] | None]]:
    grid: list[list[tuple[str, int, int] | None]] = []
    first_dt = datetime.date.fromisoformat(days[0]["date"])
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
    return grid


def render_orbit_log(contrib: dict, static: bool) -> str:
    """Centered 53-week contribution calendar with horizontal Obsidian KPI strip."""
    w, h = 880, 286
    days = contrib["days"]
    palette = ["#0e1525", "#1e3a8a", "#0284c7", "#38bdf8", "#f3b93f"]
    grid = build_contrib_grid(days)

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

    lbl_x = 32
    grid_x = 66
    grid_y = 136
    cell = 11.8
    gap = 3.0
    step = cell + gap
    grid_w = len(grid) * step - gap
    grid_right = grid_x + grid_w

    css = """
    @keyframes cellDrop { 0% { opacity: 0; transform: translateY(-4px); } 100% { opacity: 1; transform: translateY(0); } }
    .hc { opacity: 0; animation: cellDrop 0.38s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .hc { animation: none !important; opacity: 1 !important; transform: none !important; } }
    """
    if static:
        css += ".hc{animation:none!important;opacity:1!important;transform:none!important}"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Orbit Log 53 Weeks Contribution Graph">',
        f'<style>{css}</style>',
        card_shell(w, h, 18, "logbg", 40, 1024, static=static),
        f'<text x="{lbl_x}" y="34" fill="{GOLD}" font-family="{MONO}" font-size="12" font-weight="600" letter-spacing="0.3">'
        f'Orbit log &#183; {len(grid)} weeks</text>',
        f'<text x="{grid_right:.0f}" y="34" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="end">'
        f'{escape(contrib["range"]["start"])} &#8594; {escape(contrib["range"]["end"])}</text>',
    ]

    # Symmetric 4-column horizontal KPI bar centered across full card width
    stats = [
        ("Days in orbit", f'{contrib["current_streak"]["length"]} days', GOLD if contrib["current_streak"]["length"] > 0 else INK),
        ("Longest orbit", f'{contrib["longest_streak"]["length"]} days', INK),
        ("Revolutions (1y)", f'{contrib["total_contributions"]:,}', CYAN),
        ("Peak day", f'{contrib["best_day"]["count"]} ({contrib["best_day"]["date"][5:]})', GOLD),
    ]
    span_w = grid_right - lbl_x
    col_w = span_w / 4.0
    for s_idx, (s_lbl, s_val, s_col) in enumerate(stats):
        kx = lbl_x + s_idx * col_w + col_w / 2.0
        parts.append(f'<text x="{kx:.1f}" y="66" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="middle">{s_lbl}</text>')
        parts.append(f'<text x="{kx:.1f}" y="89" fill="{s_col}" font-family="{DISPLAY}" font-size="20" font-weight="600" letter-spacing="-0.3" text-anchor="middle">{escape(s_val)}</text>')
        if s_idx > 0:
            dx = lbl_x + s_idx * col_w
            parts.append(f'<line x1="{dx:.1f}" y1="54" x2="{dx:.1f}" y2="95" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>')

    parts.append(f'<line x1="{lbl_x}" y1="108" x2="{grid_right:.0f}" y2="108" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>')

    for ci, mlabel in month_labels:
        mx = grid_x + ci * step
        if mx < grid_right - 18:
            parts.append(f'<text x="{mx:.1f}" y="{grid_y - 9}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">{mlabel}</text>')

    for ri, dname in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        dy = grid_y + ri * step + cell * 0.8
        parts.append(f'<text x="{lbl_x}" y="{dy:.1f}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">{dname}</text>')

    for ci, column in enumerate(grid):
        gx = grid_x + ci * step
        for ri, cdata in enumerate(column):
            if cdata is None:
                continue
            date_s, count, lvl = cdata
            gy = grid_y + ri * step
            delay = ci * 0.011 + ri * 0.016
            plural = "s" if count != 1 else ""
            stroke = ' stroke="#ffffff" stroke-opacity="0.05" stroke-width="0.6"' if lvl == 0 else ""
            parts.append(
                f'<rect class="hc" x="{gx:.1f}" y="{gy:.1f}" width="{cell}" height="{cell}" rx="2.6" '
                f'fill="{palette[lvl]}"{stroke} style="animation-delay:{delay:.3f}s">'
                f'<title>{date_s}: {count} contribution{plural}</title></rect>'
            )

    ftr_y = grid_y + 7 * step + 21
    parts.append(
        f'<text x="{lbl_x}" y="{ftr_y:.1f}" fill="{MUTED}" font-family="{MONO}" font-size="10">'
        f'{contrib["active_days"]} active days &#183; {contrib["avg_per_active_day"]} commits/day avg</text>'
    )
    parts.append(f'<text x="{grid_right - 98:.1f}" y="{ftr_y:.1f}" fill="{MUTED}" font-family="{MONO}" font-size="9.5" text-anchor="end">Less</text>')
    lx = grid_right - 88
    for col in palette:
        parts.append(f'<rect x="{lx:.1f}" y="{ftr_y - 8.5:.1f}" width="10" height="10" rx="2.2" fill="{col}"/>')
        lx += 13
    parts.append(f'<text x="{grid_right:.1f}" y="{ftr_y:.1f}" fill="{MUTED}" font-family="{MONO}" font-size="9.5" text-anchor="end">More</text>')

    parts.append('</svg>')
    return "".join(parts)


def render_rhythm(telemetry: dict, contrib: dict, static: bool) -> str:
    """24-hour IST polar clock and vibrant Sapphire-Cyan-Gold weekday commit distribution."""
    w, h = 880, 254
    cadence = telemetry.get("cadence", {})
    hours = cadence.get("ist_hours") or [0] * 24
    weekdays = cadence.get("weekdays") or [{"day": d, "count": 0} for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]]
    sampled = cadence.get("commits_sampled", 0)
    peak_hr = cadence.get("peak_hour_ist", 0)
    night_commits = cadence.get("night_commits", 0)
    top_day = cadence.get("top_day", "Tue")

    css = """
    @keyframes barUp { from { transform: scaleY(0); } to { transform: scaleY(1); } }
    .wbar { transform-box: fill-box; transform-origin: center bottom; animation: barUp 0.75s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .wbar { animation: none !important; transform: none !important; } }
    """
    if static:
        css = ".wbar { animation: none !important; transform: none !important; }"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="24-Hour Coding Cadence Polar Clock">',
        f'<style>{css}</style>',
        card_shell(w, h, 18, "rhybg", 36, 2048, static=static),
        '<defs>'
        '<linearGradient id="wbarGold" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#fef08a"/><stop offset="50%" stop-color="#f3b93f"/><stop offset="100%" stop-color="#c86400"/>'
        '</linearGradient>'
        '<linearGradient id="wbarBlue" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#38bdf8"/><stop offset="55%" stop-color="#3b82f6"/><stop offset="100%" stop-color="#1d4ed8"/>'
        '</linearGradient>'
        '</defs>',
        f'<text x="28" y="34" fill="{GOLD}" font-family="{MONO}" font-size="12" font-weight="600" letter-spacing="0.4">Solar cadence &#183; 24h IST</text>',
        f'<text x="{w - 28}" y="34" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="end">{sampled} commits sampled (IST)</text>',
    ]

    pcx, pcy = 138.0, 146.0
    r_inner, r_outer = 24.0, 74.0
    max_h = max(hours) or 1

    for ring_r in (38, 56, 74):
        parts.append(f'<circle cx="{pcx}" cy="{pcy}" r="{ring_r}" fill="none" stroke="#ffffff" stroke-opacity="0.08" stroke-width="0.8" stroke-dasharray="2 4"/>')

    if not static:
        parts.append(
            f'<line x1="{pcx}" y1="{pcy}" x2="{pcx}" y2="{pcy - r_outer}" stroke="{GOLD}" stroke-opacity="0.40" stroke-width="1.3">'
            f'<animateTransform attributeName="transform" type="rotate" from="0 {pcx} {pcy}" to="360 {pcx} {pcy}" dur="24s" repeatCount="indefinite"/>'
            f'</line>'
        )

    for hr in range(24):
        ang = math.radians(hr * 15 - 90)
        cnt = hours[hr]
        frac = cnt / max_h
        r_tip = r_inner + 4 + frac * (r_outer - r_inner - 4)
        x0 = pcx + r_inner * math.cos(ang)
        y0 = pcy + r_inner * math.sin(ang)
        x1 = pcx + r_tip * math.cos(ang)
        y1 = pcy + r_tip * math.sin(ang)
        is_night = hr >= 21 or hr <= 2
        if hr == peak_hr:
            col = GOLD
        elif is_night:
            col = CYAN
        elif cnt > 0:
            col = "#818cf8"
        else:
            col = "#334155"
        op = 0.42 + 0.58 * frac if cnt > 0 else 0.25
        parts.append(
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
            f'stroke="{col}" stroke-width="{3.8 if cnt > 0 else 1.5}" stroke-linecap="round" opacity="{op:.2f}"/>'
        )

    for hr, lbl, dx, dy in [(0, "00h", 0, -83), (6, "06h", 86, 4), (12, "12h", 0, 91), (18, "18h", -88, 4)]:
        parts.append(f'<text x="{pcx + dx}" y="{pcy + dy}" fill="{MUTED}" font-family="{MONO}" font-size="9" text-anchor="middle">{lbl}</text>')
    parts.append(f'<circle cx="{pcx}" cy="{pcy}" r="20" fill="{GOLD}" opacity="0.10"/>')
    parts.append(f'<circle cx="{pcx}" cy="{pcy}" r="18" fill="#070a12" stroke="{GOLD}" stroke-opacity="0.32" stroke-width="1"/>')
    parts.append(f'<text x="{pcx}" y="{pcy + 3.5}" fill="{GOLD}" font-family="{MONO}" font-size="9.5" font-weight="600" text-anchor="middle">{peak_hr:02d}:00</text>')

    wx0 = 286
    wy_base = 196
    w_max_h = 98.0
    max_w = max((d["count"] for d in weekdays), default=1) or 1
    parts.append(f'<text x="{wx0}" y="68" fill="{SILVER}" font-family="{MONO}" font-size="11">Weekday velocity</text>')
    for idx, wd in enumerate(weekdays):
        bx = wx0 + idx * 46
        cnt = wd["count"]
        bh = max(6.0, (cnt / max_w) * w_max_h)
        by = wy_base - bh
        is_top = wd["day"] == top_day
        bfill = "url(#wbarGold)" if is_top else "url(#wbarBlue)"
        delay = 0.05 * idx
        parts.append(f'<rect x="{bx}" y="{wy_base - w_max_h}" width="26" height="{w_max_h}" rx="5" fill="#060911" stroke="#ffffff" stroke-opacity="0.04" stroke-width="0.6"/>')
        parts.append(f'<rect class="wbar" x="{bx}" y="{by:.1f}" width="26" height="{bh:.1f}" rx="5" fill="{bfill}" style="animation-delay:{delay:.2f}s"/>')
        parts.append(f'<text x="{bx + 13}" y="{by - 6:.1f}" fill="{GOLD if is_top else SILVER}" font-family="{MONO}" font-size="9" text-anchor="middle">{cnt}</text>')
        parts.append(f'<text x="{bx + 13}" y="{wy_base + 16}" fill="{GOLD if is_top else MUTED}" font-family="{MONO}" font-size="10" text-anchor="middle">{wd["day"]}</text>')

    div_x = 636
    parts.append(f'<line x1="{div_x}" y1="54" x2="{div_x}" y2="{h - 24}" stroke="#ffffff" stroke-opacity="0.07" stroke-width="1"/>')
    night_pct = round(night_commits * 100 / max(1, sampled))
    metrics = [
        ("Peak focus hour", f'{peak_hr:02d}:00 IST', GOLD),
        ("Late-night share (21\u201303h)", f'{night_commits} commits ({night_pct}%)', CYAN),
        ("Pace per active day", f'{contrib["avg_per_active_day"]} commits/day', INK),
    ]
    mx = div_x + 24
    my = 76
    for label, val, col in metrics:
        parts.append(f'<text x="{mx}" y="{my}" fill="{MUTED}" font-family="{MONO}" font-size="10.5">{label}</text>')
        parts.append(f'<text x="{mx}" y="{my + 20}" fill="{col}" font-family="{DISPLAY}" font-size="17.5" font-weight="600" letter-spacing="-0.2">{escape(val)}</text>')
        my += 56

    parts.append('</svg>')
    return "".join(parts)


def render_social_buttons() -> list[tuple[str, str]]:
    """Obsidian Glass clickable pill SVGs (matching card system, zero external badge URLs)."""
    h = 36
    specs = [
        (
            "btn-github.svg",
            94,
            "GitHub",
            "#e2e8f0",
            '<path transform="translate(12,9) scale(0.75)" fill="#cbd5e1" fill-rule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"/>',
        ),
        (
            "btn-repos.svg",
            126,
            "Repositories",
            "#cbd5e1",
            '<g transform="translate(13,10)" fill="none" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20" transform="scale(0.68)"/></g>',
        ),
        (
            "btn-linkedin.svg",
            102,
            "LinkedIn",
            "#e2e8f0",
            '<g transform="translate(12,10)"><rect x="0.5" y="0.5" width="15" height="15" rx="3" fill="none" stroke="#60a5fa" stroke-width="1.3"/><circle cx="4.8" cy="5" r="1" fill="#60a5fa"/><line x1="4.8" y1="7.4" x2="4.8" y2="12.2" stroke="#60a5fa" stroke-width="1.4" stroke-linecap="round"/><path d="M8 12.2V9.3c0-1.1.7-1.8 1.6-1.8.9 0 1.4.7 1.4 1.8v2.9" fill="none" stroke="#60a5fa" stroke-width="1.4" stroke-linecap="round"/></g>',
        ),
        (
            "btn-x.svg",
            60,
            "X",
            "#e2e8f0",
            '<path transform="translate(12,10.5) scale(0.64)" fill="#e2e8f0" d="M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z"/>',
        ),
        (
            "btn-instagram.svg",
            114,
            "Instagram",
            "#e2e8f0",
            '<g transform="translate(12,10)" fill="none" stroke="#f472b6" stroke-width="1.35"><rect x="1" y="1" width="14" height="14" rx="4"/><circle cx="8" cy="8" r="3.2"/><circle cx="11.8" cy="4.2" r="0.8" fill="#f472b6" stroke="none"/></g>',
        ),
        (
            "btn-email.svg",
            86,
            "Email",
            "#fffdf1",
            '<g transform="translate(12,11.5)" fill="none" stroke="#f3b93f" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><rect x="0.5" y="0.5" width="15" height="11.5" rx="2.2"/><path d="M1.2 1.8l6.8 4.8 6.8-4.8"/></g>',
        ),
    ]

    rendered = []
    for fname, w, label, txt_col, icon_svg in specs:
        is_email = fname == "btn-email.svg"
        bg_top = "#18140d" if is_email else "#111827"
        bg_bot = "#0b0d14" if is_email else "#090d16"
        rim_top = "#f3b93f" if is_email else "#ffffff"
        rim_op = "0.34" if is_email else "0.18"
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
            f'<defs>'
            f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{bg_top}"/><stop offset="100%" stop-color="{bg_bot}"/></linearGradient>'
            f'<linearGradient id="rim" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{rim_top}" stop-opacity="{rim_op}"/><stop offset="100%" stop-color="#94a3b8" stop-opacity="0.06"/></linearGradient>'
            f'</defs>'
            f'<rect width="{w}" height="{h}" rx="10" fill="url(#bg)"/>'
            f'<rect x="0.6" y="0.6" width="{w-1.2}" height="{h-1.2}" rx="10" fill="none" stroke="url(#rim)" stroke-width="1.1"/>'
            f'{icon_svg}'
            f'<text x="35" y="22.5" fill="{txt_col}" font-family="{SANS}" font-size="13" font-weight="500">{escape(label)}</text>'
            f'</svg>'
        )
        rendered.append((fname, svg))
    return rendered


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
    write_svg("solar-rhythm.svg", render_rhythm(telemetry, contrib, static))
    for bname, bsvg in render_social_buttons():
        write_svg(bname, bsvg)


if __name__ == "__main__":
    main()
