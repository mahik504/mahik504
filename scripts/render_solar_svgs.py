#!/usr/bin/env python3
"""Render the Interstellar Solar System SVG suite + interactive README log for mahik504.

Generates self-contained animated SVGs in assets/:
  - solar-orbits.svg     (880x550)  Interstellar Gargantua Sun (GitHub avatar), 6 project
                                     planets with custom vector emblems, glowing halos, diamond
                                     stardust glitter, spinning language moons & shooting comets
  - solar-about.svg      (1020x808) "THE SUN" neofetch card matching portrait-ascii.svg scale
  - moon-01..04.svg      (440x214)  Detailed Mission-Control animated HUD cards for flagships
  - solar-planets.svg    (880x292)  Verified source-code language mass with Interstellar gradients
  - solar-log.svg        (880x274)  53-week Deep-Space Indigo -> Gargantua Gold heatmap
  - solar-arcade.svg     (880x210)  "ENDURANCE SWEEP" animated contribution calendar game
  - solar-rhythm.svg     (880x252)  24h IST polar commit clock & 7-day engineering cadence
  - solar-milestones.svg (880x124)  Verified engineering milestones & GitHub highlights strip

Also updates the <!-- TELEMETRY:START --> ... <!-- TELEMETRY:END --> interactive <details>
monthly/peak-day explorer inside README.md. Supports STATIC=1 for frozen QA snapshots.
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
README_PATH = os.path.join(ROOT, "README.md")

SANS = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SFMono-Regular', Menlo, Consolas, 'Liberation Mono', monospace"

# Interstellar Gargantua & Deep Space Palette
BG_DEEP = "#040711"
BG_MID = "#091124"
BG_TOP = "#0c1630"
FRAME = "#22304a"
INK = "#fffdf1"        # Photon flare crisp warm white
SILVER = "#cbd5e1"
MUTED = "#7c8ea8"
GOLD = "#f3b93f"       # Gargantua Photon Gold
AMBER = "#c86400"      # Accretion Burnt Amber
CYAN = "#38bdf8"       # Miller's Sapphire / Ice Cyan
INDIGO = "#6366f1"

LANG_META = {
    "Python": {"color": "#38bdf8", "grad": ("#7dd3fc", "#0284c7"), "text": "#fff", "short": "PY"},
    "TypeScript": {"color": "#60a5fa", "grad": ("#93c5fd", "#2563eb"), "text": "#fff", "short": "TS"},
    "Go": {"color": "#22d3ee", "grad": ("#a5f3fc", "#0891b2"), "text": "#06202a", "short": "GO"},
    "JavaScript": {"color": "#f3b93f", "grad": ("#fef08a", "#c86400"), "text": "#0f172a", "short": "JS"},
    "HTML/CSS": {"color": "#fb7185", "grad": ("#fda4af", "#e11d48"), "text": "#fff", "short": "WEB"},
    "Shell": {"color": "#34d399", "grad": ("#6ee7b7", "#059669"), "text": "#052e16", "short": "SH"},
}

PLANET_THEMES = {
    "AstroVerse": {
        "c1": "#bae6fd", "c2": "#0284c7", "c3": "#082f49", "glow": "#38bdf8", "icon": "exoplanet",
    },
    "limitless-claude": {
        "c1": "#fef08a", "c2": "#f3b93f", "c3": "#9a3412", "glow": "#f3b93f", "icon": "gateway",
    },
    "orchestra-workflow": {
        "c1": "#ddd6fe", "c2": "#6366f1", "c3": "#1e1b4b", "glow": "#818cf8", "icon": "endurance",
    },
    "XplainAI": {
        "c1": "#a7f3d0", "c2": "#0d9488", "c3": "#042f2e", "glow": "#34d399", "icon": "prism",
    },
    "Code-and-Paint": {
        "c1": "#fecdd3", "c2": "#e11d48", "c3": "#4c0519", "glow": "#fb7185", "icon": "brush",
    },
    "lyra": {
        "c1": "#bfdbfe", "c2": "#2563eb", "c3": "#172554", "glow": "#60a5fa", "icon": "tesseract",
    },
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
    rng = random.Random(seed)
    out = []
    for idx in range(count):
        x = rng.uniform(14, w - 14)
        y = rng.uniform(min_y, h - max_y_pad)
        r = rng.uniform(0.6, 1.5)
        op = rng.uniform(0.18, 0.72)
        color = "#fffdf1" if idx % 5 else ("#f3b93f" if idx % 3 == 0 else "#bae6fd")

        if glitter and idx % 13 == 0:
            s = rng.uniform(3.2, 5.4)
            d = (
                f"M{x:.1f},{y-s:.1f} L{x+s*0.24:.1f},{y-s*0.24:.1f} L{x+s:.1f},{y:.1f} "
                f"L{x+s*0.24:.1f},{y+s*0.24:.1f} L{x:.1f},{y+s:.1f} L{x-s*0.24:.1f},{y+s*0.24:.1f} "
                f"L{x-s:.1f},{y:.1f} L{x-s*0.24:.1f},{y-s*0.24:.1f} Z"
            )
            if twinkle and not static:
                dur = rng.uniform(2.6, 4.8)
                begin = rng.uniform(0.0, 2.2)
                out.append(
                    f'<path d="{d}" fill="{color}" opacity="{op:.2f}">'
                    f'<animate attributeName="opacity" values="0.15;0.95;0.15" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
                    f'</path>'
                )
            else:
                out.append(f'<path d="{d}" fill="{color}" opacity="{op:.2f}"/>')
        elif twinkle and not static and idx % 8 == 0:
            dur = rng.uniform(2.8, 5.2)
            begin = rng.uniform(0.0, 2.5)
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
    glow_cx: str = "50%",
    glow_cy: str = "22%",
    static: bool = False,
    glitter: bool = True,
) -> str:
    return (
        f'<defs>'
        f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="0.2" y2="1">'
        f'<stop offset="0%" stop-color="{BG_TOP}"/><stop offset="52%" stop-color="{BG_MID}"/><stop offset="100%" stop-color="{BG_DEEP}"/>'
        f'</linearGradient>'
        f'<radialGradient id="{grad_id}_g1" cx="{glow_cx}" cy="{glow_cy}" r="65%">'
        f'<stop offset="0%" stop-color="#f3b93f" stop-opacity="0.065"/>'
        f'<stop offset="50%" stop-color="#c86400" stop-opacity="0.025"/>'
        f'<stop offset="100%" stop-color="{BG_DEEP}" stop-opacity="0"/>'
        f'</radialGradient>'
        f'<radialGradient id="{grad_id}_g2" cx="15%" cy="85%" r="55%">'
        f'<stop offset="0%" stop-color="#0284c7" stop-opacity="0.075"/>'
        f'<stop offset="100%" stop-color="{BG_DEEP}" stop-opacity="0"/>'
        f'</radialGradient>'
        f'</defs>'
        f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#{grad_id})"/>'
        f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#{grad_id}_g1)"/>'
        f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#{grad_id}_g2)"/>'
        f'{starfield(w, h, star_count, seed, twinkle=True, glitter=glitter, static=static)}'
        f'<rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="{rx}" fill="none" stroke="{FRAME}" stroke-width="1.2"/>'
    )


def project_emblem(kind: str, cx: float, cy: float, r: float) -> str:
    """Custom crisp vector emblem for each project planet (replaces generic 2-letter text)."""
    s = r * 0.56
    if kind == "exoplanet":
        # AstroVerse: crescent transit eclipse + tilted ring + 4-point star
        return (
            f'<circle cx="{cx - s*0.18:.1f}" cy="{cy + s*0.08:.1f}" r="{s*0.62:.1f}" fill="none" stroke="#fffdf1" stroke-width="{max(1.3, r*0.1):.1f}"/>'
            f'<circle cx="{cx + s*0.38:.1f}" cy="{cy - s*0.32:.1f}" r="{s*0.26:.1f}" fill="#f3b93f"/>'
            f'<path d="M{cx - s*0.95:.1f},{cy + s*0.35:.1f} Q{cx:.1f},{cy - s*0.35:.1f} {cx + s*0.95:.1f},{cy + s*0.18:.1f}" fill="none" stroke="#fffdf1" stroke-width="{max(1.1, r*0.08):.1f}" stroke-linecap="round"/>'
        )
    if kind == "gateway":
        # limitless-claude: high-voltage router node fanning to 3 tier endpoints
        sw = max(1.3, r * 0.1)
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
        # orchestra-workflow: Endurance-style 5-module orbital docking ring
        sw = max(1.2, r * 0.09)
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
        # XplainAI: epistemic knowledge prism & verified vertex constellation
        sw = max(1.2, r * 0.09)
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
        # Code&Paint: generative brush nib & smooth shader wave
        sw = max(1.3, r * 0.1)
        return (
            f'<path d="M{cx - s*0.6:.1f},{cy + s*0.48:.1f} Q{cx - s*0.2:.1f},{cy - s*0.58:.1f} {cx + s*0.64:.1f},{cy - s*0.44:.1f}" fill="none" stroke="#fffdf1" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
            f'<polygon points="{cx + s*0.2:.1f},{cy + s*0.1:.1f} {cx + s*0.64:.1f},{cy - s*0.46:.1f} {cx + s*0.44:.1f},{cy + s*0.52:.1f}" fill="#fffdf1" opacity="0.9"/>'
        )
    # LYRA: Isometric Tesseract cube wireframe
    sw = max(1.2, r * 0.085)
    return (
        f'<polygon points="{cx:.1f},{cy-s*0.72:.1f} {cx+s*0.64:.1f},{cy-s*0.34:.1f} {cx+s*0.64:.1f},{cy+s*0.36:.1f} {cx:.1f},{cy+s*0.74:.1f} {cx-s*0.64:.1f},{cy+s*0.36:.1f} {cx-s*0.64:.1f},{cy-s*0.34:.1f}" '
        f'fill="none" stroke="#fffdf1" stroke-width="{sw:.1f}"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{s*0.26:.1f}" fill="#f3b93f"/>'
    )


def lang_badge(lang: str, cx: float, cy: float, r: float = 14.0) -> str:
    meta = LANG_META.get(lang, {"color": "#64748b", "text": "#ffffff", "short": lang[:2].upper()})
    col = meta["color"]
    txt = meta["text"]
    short = meta["short"]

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
    elif lang == "Python":
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#0c2d48"/>'
            f'<path d="M{cx - r*0.42:.1f},{cy - r*0.08:.1f} v-{r*0.34:.1f} q0,-{r*0.24:.1f} {r*0.42:.1f},-{r*0.24:.1f} q{r*0.42:.1f},0 {r*0.42:.1f},{r*0.24:.1f} v{r*0.26:.1f} h-{r*0.56:.1f} v{r*0.14:.1f} h{r*0.62:.1f} q{r*0.18:.1f},0 {r*0.18:.1f},{r*0.28:.1f} q0,{r*0.28:.1f} -{r*0.32:.1f},{r*0.28:.1f}" fill="#38bdf8"/>'
            f'<path d="M{cx + r*0.42:.1f},{cy + r*0.08:.1f} v{r*0.34:.1f} q0,{r*0.24:.1f} -{r*0.42:.1f},{r*0.24:.1f} q-{r*0.42:.1f},0 -{r*0.42:.1f},-{r*0.24:.1f} v-{r*0.26:.1f} h{r*0.56:.1f} v-{r*0.14:.1f} h-{r*0.62:.1f} q-{r*0.18:.1f},0 -{r*0.18:.1f},-{r*0.28:.1f} q0,-{r*0.28:.1f} {r*0.32:.1f},-{r*0.28:.1f}" fill="#f3b93f"/>'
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
            f'<text x="{cx:.1f}" y="{cy + r*0.28:.1f}" fill="{txt}" font-family="{MONO}" font-size="{r*0.66:.1f}" font-weight="700" text-anchor="middle">{escape(short)}</text>'
        )
    return (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 3:.1f}" fill="{col}" opacity="0.18"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#081020"/>'
        f'{inner}'
    )


def sun_portrait_b64() -> str:
    """Crop Mahaveer's GitHub profile picture tightly around his head/suit/skyline
    and lift contrast gently so it glows crisply inside the Gargantua Sun."""
    src = os.path.join(ASSETS, "source-photo.jpg")
    im = Image.open(src).convert("RGB")
    w, h = im.size
    # Portrait stands around x ~ 50% (0.24..0.78), upper torso & skyline (0.28..0.82)
    left = int(w * 0.25)
    top = int(h * 0.28)
    side = int(min(w, h) * 0.54)
    crop = im.crop((left, top, min(w, left + side), min(h, top + side))).resize((192, 192), Image.Resampling.LANCZOS)
    crop = ImageEnhance.Brightness(crop).enhance(1.38)
    crop = ImageEnhance.Contrast(crop).enhance(1.18)
    buf = io.BytesIO()
    crop.save(buf, format="JPEG", quality=90, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def render_orbits(telemetry: dict, contrib: dict, static: bool) -> str:
    """Living Interstellar galaxy: Gargantua Sun (GitHub avatar), 6 glowing project planets
    with custom project vector emblems, spinning language moons, stardust glitter, and comets."""
    w, h = 880, 550
    cx, cy = 440.0, 278.0
    avatar_b64 = sun_portrait_b64()
    planets = telemetry.get("orbit_planets", [])[:6]
    comets = telemetry.get("comets", [])[:3]

    css = """
    @keyframes cometFade { 0% { opacity: 0; } 8% { opacity: 1; } 68% { opacity: 1; } 82% { opacity: 0; } 100% { opacity: 0; } }
    @keyframes orbitReveal { from { opacity: 0; } to { opacity: 1; } }
    .comet { opacity: 0; animation: cometFade 11s linear infinite; }
    .planets-layer { opacity: 0; animation: orbitReveal 0.45s ease-out 0.35s forwards; }
    @media (prefers-reduced-motion: reduce) {
      .comet { animation: none !important; opacity: 0.75 !important; }
      .planets-layer { animation: none !important; opacity: 1 !important; }
    }
    """
    if static:
        css = ".comet { opacity: 0.9 !important; } .planets-layer { opacity: 1 !important; }"

    # Planet sphere radial gradients + Gaussian glow filters
    planet_defs = []
    for pname, pt in PLANET_THEMES.items():
        pid = re.sub(r"[^a-z0-9]", "", pname.lower())
        planet_defs.append(
            f'<radialGradient id="pgrad_{pid}" cx="32%" cy="28%" r="72%">'
            f'<stop offset="0%" stop-color="{pt["c1"]}"/>'
            f'<stop offset="52%" stop-color="{pt["c2"]}"/>'
            f'<stop offset="100%" stop-color="{pt["c3"]}"/>'
            f'</radialGradient>'
        )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="Mahaveer Singh Gehlot Interstellar Solar System">',
        f'<style>{css}</style>',
        card_shell(w, h, 14, "orbitbg", 185, 504, "50%", "50%", static=static, glitter=True),
        '<defs>',
        '<filter id="softGlow" x="-40%" y="-40%" width="180%" height="180%">'
        '<feGaussianBlur stdDeviation="4.5" result="blur"/>'
        '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
        '</filter>',
        '<radialGradient id="gargantuaCorona" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#fffdf1" stop-opacity="0.72"/>'
        '<stop offset="32%" stop-color="#f3b93f" stop-opacity="0.44"/>'
        '<stop offset="65%" stop-color="#c86400" stop-opacity="0.18"/>'
        '<stop offset="100%" stop-color="#040711" stop-opacity="0"/>'
        '</radialGradient>',
        '<linearGradient id="accretionArc" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#c86400" stop-opacity="0.1"/>'
        '<stop offset="35%" stop-color="#f3b93f" stop-opacity="0.88"/>'
        '<stop offset="50%" stop-color="#fffdf1" stop-opacity="0.98"/>'
        '<stop offset="65%" stop-color="#f3b93f" stop-opacity="0.88"/>'
        '<stop offset="100%" stop-color="#c86400" stop-opacity="0.1"/>'
        '</linearGradient>',
        '<clipPath id="sunClip"><circle cx="440" cy="278" r="40"/></clipPath>',
        f'<clipPath id="orbitCardClip"><rect width="{w}" height="{h}" rx="14"/></clipPath>',
        '<linearGradient id="cometTailGold" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>'
        '<stop offset="65%" stop-color="#f3b93f" stop-opacity="0.65"/>'
        '<stop offset="100%" stop-color="#fffdf1" stop-opacity="0.98"/>'
        '</linearGradient>',
        '<linearGradient id="cometTailCyan" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#6366f1" stop-opacity="0"/>'
        '<stop offset="65%" stop-color="#38bdf8" stop-opacity="0.68"/>'
        '<stop offset="100%" stop-color="#fffdf1" stop-opacity="0.98"/>'
        '</linearGradient>',
        "".join(planet_defs),
        '</defs>',
    ]

    # Top telemetry bar
    parts.append(
        f'<text x="26" y="34" fill="{SILVER}" font-family="{MONO}" font-size="11.5" letter-spacing="2.2">'
        f'SOLAR SYSTEM &#183; @{escape(telemetry["username"].upper())}</text>'
    )
    parts.append(
        f'<text x="{w - 26}" y="34" fill="{MUTED}" font-family="{MONO}" font-size="11" text-anchor="end">'
        f'<tspan fill="{GOLD}" font-weight="600">{contrib["total_contributions"]:,}</tspan> REVOLUTIONS'
        f'  &#183;  {telemetry["total_authored_files"]} SOURCE FILES  &#183;  PUNE</text>'
    )

    # 6 concentric elliptical orbits
    orbit_radii = [
        (134, 74),
        (180, 98),
        (228, 122),
        (276, 146),
        (326, 172),
        (378, 198),
    ]
    for idx, (rx, ry) in enumerate(orbit_radii):
        x_start = cx - rx
        col_o = "#38bdf8" if idx % 2 == 0 else "#f3b93f"
        parts.append(
            f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx}" ry="{ry}" fill="none" '
            f'stroke="{col_o}" stroke-opacity="{0.22 - idx*0.02:.2f}" stroke-width="1.05" stroke-dasharray="2.5 6"/>'
        )
        parts.append(
            f'<path id="orbit{idx}" d="M{x_start:.1f},{cy:.1f} '
            f'a{rx},{ry} 0 1,0 {2*rx},0 a{rx},{ry} 0 1,0 {-2*rx},0" fill="none"/>'
        )

    # 3 shooting comets clipped cleanly inside card
    parts.append('<g clip-path="url(#orbitCardClip)">')
    comet_tracks = [
        ("M-120,86 L980,206", 12.5, -1.5, "cometTailGold", GOLD, 6.2),
        ("M-120,422 L980,282", 15.0, -6.5, "cometTailCyan", CYAN, -7.2),
        ("M-120,235 L980,445", 17.5, -11.0, "cometTailGold", "#a5b4fc", 10.8),
    ]
    for idx, (cpath, cdur, cbegin, tail_id, head_col, rot) in enumerate(comet_tracks):
        cname = comets[idx]["repo"] if idx < len(comets) else ""
        if static:
            sx, sy, srot = [(710, 108, 10), (140, 448, -10), (775, 425, 12)][idx]
            parts.append(
                f'<g transform="translate({sx},{sy}) rotate({srot})">'
                f'<polygon points="-78,-0.4 0,-2.6 0,2.6 -78,0.4" fill="url(#{tail_id})"/>'
                f'<circle cx="0" cy="0" r="3.4" fill="#fffdf1" filter="url(#softGlow)"/>'
                f'<circle cx="0" cy="0" r="7.5" fill="{head_col}" opacity="0.28"/>'
                f'</g>'
            )
            if cname:
                parts.append(f'<text x="{sx + 10}" y="{sy + 4}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">{escape(cname)}</text>')
        else:
            parts.append(
                f'<g class="comet" style="animation-duration:{cdur}s;animation-delay:{cbegin}s">'
                f'<g transform="rotate({rot})">'
                f'<polygon points="-82,-0.4 0,-2.5 0,2.5 -82,0.4" fill="url(#{tail_id})"/>'
                f'<circle cx="0" cy="0" r="3.4" fill="#fffdf1" filter="url(#softGlow)"/>'
                f'<circle cx="0" cy="0" r="8" fill="{head_col}" opacity="0.28"/>'
                f'</g>'
                f'<text x="10" y="-6" fill="{SILVER}" opacity="0.88" font-family="{MONO}" font-size="9">{escape(cname)}</text>'
                f'<animateMotion dur="{cdur}s" begin="{cbegin}s" repeatCount="indefinite" path="{cpath}"/>'
                f'</g>'
            )
    parts.append('</g>')

    # Center Gargantua Sun + GitHub Portrait + Accretion Lensing Ring
    if not static:
        parts.append(
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="94" fill="url(#gargantuaCorona)">'
            f'<animate attributeName="r" values="88;104;88" dur="4.4s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.84;1;0.84" dur="4.4s" repeatCount="indefinite"/>'
            f'</circle>'
        )
        parts.append(
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="50" fill="none" stroke="{GOLD}" stroke-opacity="0.38" stroke-width="1.2" stroke-dasharray="3 5">'
            f'<animateTransform attributeName="transform" type="rotate" from="0 {cx:.0f} {cy:.0f}" to="360 {cx:.0f} {cy:.0f}" dur="42s" repeatCount="indefinite"/>'
            f'</circle>'
        )
    else:
        parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="94" fill="url(#gargantuaCorona)"/>')
        parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="50" fill="none" stroke="{GOLD}" stroke-opacity="0.38" stroke-width="1.2" stroke-dasharray="3 5"/>')

    # Horizontal Gargantua accretion disk behind the portrait
    parts.append(
        f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="74" ry="15" transform="rotate(-10 {cx:.0f} {cy:.0f})" '
        f'fill="none" stroke="url(#accretionArc)" stroke-width="2.2" filter="url(#softGlow)" opacity="0.72"/>'
    )
    parts.append(
        f'<image href="data:image/jpeg;base64,{avatar_b64}" x="400" y="238" width="80" height="80" '
        f'clip-path="url(#sunClip)" preserveAspectRatio="xMidYMid slice"/>'
    )
    # Photon sphere gold-white border around Mahaveer's avatar
    parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="40.5" fill="none" stroke="{GOLD}" stroke-width="2.5" filter="url(#softGlow)"/>')
    parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="41.5" fill="none" stroke="{INK}" stroke-opacity="0.45" stroke-width="0.9"/>')

    # Orbiting Project Planets with Custom Vector Icons & Language Moons
    parts.append('<g class="planets-layer">')
    static_angles = [-155, -28, 35, 138, -95, 198]
    for idx, p in enumerate(planets):
        rx, ry = orbit_radii[idx]
        pr = p["radius"]
        repo = p["repo"]
        pt = PLANET_THEMES.get(repo, {"c1": "#bae6fd", "c2": p["color"], "c3": "#0f172a", "glow": p["color"], "icon": "exoplanet"})
        pid = re.sub(r"[^a-z0-9]", "", repo.lower())
        moons = p["moons"][:3]
        moon_tags = " \u00b7 ".join(LANG_META.get(m, {"short": m[:2].upper()})["short"] for m in moons)

        planet_body = []
        # Atmospheric glow halo + glitter spark beside planet
        planet_body.append(f'<circle r="{pr + 7:.1f}" fill="{pt["glow"]}" opacity="0.18"/>')
        if p.get("ring"):
            planet_body.append(
                f'<ellipse rx="{pr + 11:.1f}" ry="{pr * 0.34:.1f}" transform="rotate(-16)" '
                f'fill="none" stroke="{pt["c1"]}" stroke-opacity="0.58" stroke-width="1.35"/>'
            )
        planet_body.append(f'<circle r="{pr:.1f}" fill="url(#pgrad_{pid})" filter="url(#softGlow)"/>')
        planet_body.append(f'<circle r="{pr:.1f}" fill="none" stroke="{INK}" stroke-opacity="0.24" stroke-width="0.8"/>')
        # Custom crisp vector project icon inside the planet (NO generic 2-letter text!)
        planet_body.append(project_emblem(pt["icon"], 0.0, 0.0, pr))

        # Spinning language moons orbiting THIS planet
        for m_i, m_lang in enumerate(moons):
            m_meta = LANG_META.get(m_lang, {"color": "#e2e8f0"})
            m_dist = pr + 10 + m_i * 6.8
            m_dur = 3.8 + m_i * 2.4
            m_angle = m_i * 115
            if static:
                rad_m = math.radians(m_angle)
                mx = m_dist * math.cos(rad_m)
                my = m_dist * math.sin(rad_m)
                planet_body.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="3.4" fill="{m_meta["color"]}" stroke="#040711" stroke-width="0.7"/>')
            else:
                planet_body.append(
                    f'<g>'
                    f'<animateTransform attributeName="transform" type="rotate" from="{m_angle}" to="{m_angle + 360}" dur="{m_dur:.1f}s" repeatCount="indefinite"/>'
                    f'<circle cx="{m_dist:.1f}" cy="0" r="4.5" fill="{m_meta["color"]}" opacity="0.22"/>'
                    f'<circle cx="{m_dist:.1f}" cy="0" r="3.2" fill="{m_meta["color"]}" stroke="#040711" stroke-width="0.6"/>'
                    f'</g>'
                )

        # Crisp upright project label + moon tag below planet
        planet_body.append(
            f'<text y="{pr + 16:.1f}" fill="{INK}" font-family="{SANS}" font-size="11.5" font-weight="600" '
            f'text-anchor="middle">{escape(p["label"])}</text>'
        )
        planet_body.append(
            f'<text y="{pr + 28:.1f}" fill="{MUTED}" font-family="{MONO}" font-size="9" '
            f'text-anchor="middle">{escape(moon_tags)}</text>'
        )

        if static:
            rad = math.radians(static_angles[idx % len(static_angles)])
            px = cx + rx * math.cos(rad)
            py = cy + ry * math.sin(rad)
            parts.append(f'<g transform="translate({px:.1f},{py:.1f})">{"".join(planet_body)}</g>')
        else:
            parts.append(
                f'<g>{"".join(planet_body)}'
                f'<animateMotion dur="{p["dur"]:.1f}s" begin="{p["begin"]:.1f}s" repeatCount="indefinite">'
                f'<mpath href="#orbit{idx}" xlink:href="#orbit{idx}"/>'
                f'</animateMotion></g>'
            )

    parts.append('</g>')

    # Bottom footer with moon color key
    parts.append(f'<text x="26" y="{h - 17}" fill="{MUTED}" font-family="{MONO}" font-size="10">github.com/{escape(telemetry["username"])}</text>')
    key_items = [("PY", "#38bdf8"), ("TS", "#60a5fa"), ("GO", "#22d3ee"), ("JS", "#f3b93f"), ("WEB", "#fb7185")]
    kx = 248
    for klabel, kcol in key_items:
        parts.append(f'<circle cx="{kx}" cy="{h - 21}" r="3.2" fill="{kcol}"/>')
        parts.append(f'<text x="{kx + 7}" y="{h - 17}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">{klabel}</text>')
        kx += 42
    parts.append(
        f'<text x="{w - 26}" y="{h - 17}" fill="{MUTED}" font-family="{MONO}" font-size="10" text-anchor="end">'
        f'planets = projects  &#183;  moons = languages  &#183;  comets = recent pushes</text>'
    )
    parts.append('</svg>')
    return "".join(parts)


def render_about_neofetch(telemetry: dict, contrib: dict, static: bool) -> str:
    gap_l = 10
    w = 1010
    total_w = w + gap_l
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
    cadence = telemetry.get("cadence", {})
    peak_hr = cadence.get("peak_hour_ist", 0)

    rows = [
        ("BUILDING", "Limitless Claude v8.5  \u00b7  Orchestra v5.5"),
        ("RESEARCH", "AstroVerse (EvoMoE)  \u00b7  XplainAI (EGI 2.0)"),
        ("STUDIOS", "Code&Paint  \u00b7  Code&Colors  \u00b7  LYRA"),
        ("CORE", "Python  \u00b7  TypeScript  \u00b7  Go  \u00b7  JavaScript"),
        ("CADENCE", f'Peak {peak_hr:02d}:00 IST  \u00b7  {contrib["active_days"]} active days (1y)'),
        ("CODEBASE", f'{telemetry["public_repos"]} public repos  \u00b7  {telemetry["total_authored_files"]} source files'),
        ("STREAK", f'{cur_s}d active  \u00b7  {long_s}d longest  \u00b7  best {best["count"]} ({best["date"]})'),
    ]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h}" viewBox="0 0 {total_w} {h}" role="img" aria-label="THE SUN Neofetch Profile">',
        f'<style>{css}</style>',
        f'<g transform="translate({gap_l},0)">',
        card_shell(w, h, 20, "aboutbg", 56, 709, "82%", "24%", static=static),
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
        f'<text x="{pad_x}" y="{y}" fill="{SILVER}" font-family="{SANS}" font-size="21">CS undergrad in Pune. I build ML pipelines I can defend</text>'
        f'</g>'
    )
    y += 30
    parts.append(
        f'<g class="ln" style="animation-delay:0.24s">'
        f'<text x="{pad_x}" y="{y}" fill="{SILVER}" font-family="{SANS}" font-size="21">line by line, multi-provider runtimes, and tools you can run.</text>'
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

    pills = [
        ("MIT-WPU Pune", "#0c1b36", SILVER),
        ("ML + Systems", "#0b2545", "#7dd3fc"),
        ("Open Source", "#221606", GOLD),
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

    status_line_y = h - status_h
    status_y = status_line_y + 31
    parts.append(f'<line x1="0" y1="{status_line_y}" x2="{w}" y2="{status_line_y}" stroke="{FRAME}" stroke-width="1.5"/>')
    parts.append(
        f'<circle class="dot" cx="{pad_x + 7}" cy="{status_line_y + status_h/2}" r="5.5" fill="#22c55e"/>'
        f'<text x="{pad_x + 24}" y="{status_y}" fill="{MUTED}" font-family="{MONO}" font-size="18.5">'
        f'status: <tspan fill="{SILVER}">building in public</tspan></text>'
    )
    parts.append(
        f'<text x="{w - pad_x}" y="{status_y}" fill="{MUTED}" font-family="{MONO}" font-size="18" text-anchor="end">'
        f'Pune &#183; IST (UTC+5:30)</text>'
    )

    parts.append('</g></svg>')
    return "".join(parts)


def hud_schematic(kind: str, x: float, y: float, w: float, h: float, static: bool) -> str:
    """Detailed, mission-control Interstellar animated SVG schematic per project."""
    bg = (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#03060f" stroke="#23324d" stroke-width="1"/>'
        f'<line x1="{x}" y1="{y+18}" x2="{x+w}" y2="{y+18}" stroke="#162238" stroke-width="0.8"/>'
    )
    grid = (
        f'<line x1="{x+w*0.33:.1f}" y1="{y+18}" x2="{x+w*0.33:.1f}" y2="{y+h-16}" stroke="#0f192d" stroke-width="0.7" stroke-dasharray="2 3"/>'
        f'<line x1="{x+w*0.66:.1f}" y1="{y+18}" x2="{x+w*0.66:.1f}" y2="{y+h-16}" stroke="#0f192d" stroke-width="0.7" stroke-dasharray="2 3"/>'
        f'<line x1="{x+6}" y1="{y+h*0.52:.1f}" x2="{x+w-6}" y2="{y+h*0.52:.1f}" stroke="#0f192d" stroke-width="0.7" stroke-dasharray="2 3"/>'
    )

    if kind == "evomoe":
        # AstroVerse: TIC host star + transiting planet + noisy PDCSAP light curve + 3-expert softmax bars
        sx, sy = x + w * 0.5, y + 33
        hdr = (
            f'<text x="{x+7}" y="{y+12.5}" fill="{CYAN}" font-family="{MONO}" font-size="6.8">TIC &#183; PDCSAP</text>'
            f'<text x="{x+w-7}" y="{y+12.5}" fill="{MUTED}" font-family="{MONO}" font-size="6.6" text-anchor="end">1.48M PARAMS</text>'
        )
        star = (
            f'<circle cx="{sx}" cy="{sy}" r="12" fill="{GOLD}" opacity="0.16"/>'
            f'<circle cx="{sx}" cy="{sy}" r="8" fill="{GOLD}" opacity="0.92">'
            + ("" if static else '<animate attributeName="opacity" values="0.95;0.95;0.7;0.95;0.95" keyTimes="0;0.35;0.5;0.65;1" dur="4.5s" repeatCount="indefinite"/>')
            + '</circle>'
        )
        transit_dot = (
            f'<circle cx="{sx}" cy="{sy}" r="2.9" fill="#040711" stroke="{CYAN}" stroke-width="0.95"/>'
            if static
            else f'<circle cy="{sy}" r="2.9" fill="#040711" stroke="{CYAN}" stroke-width="0.95">'
                 f'<animate attributeName="cx" values="{sx-34};{sx+34};{sx-34}" dur="4.5s" repeatCount="indefinite"/>'
                 f'</circle>'
        )
        # Raw scatter points + detrended cyan dip + golden nadir dot
        scatter_pts = [(12, 54), (24, 52), (35, 55), (46, 53), (58, 56), (69, 68), (79, 73), (90, 67), (102, 55), (114, 53), (128, 55), (144, 53)]
        dots = "".join(f'<circle cx="{x+dx}" cy="{y+dy}" r="1.1" fill="#64748b" opacity="0.7"/>' for dx, dy in scatter_pts)
        curve = (
            f'<path d="M{x+8},{y+54} L{x+56},{y+54} Q{x+64},{y+54} {x+69},{y+68} Q{x+79},{y+77} {x+89},{y+68} Q{x+94},{y+54} {x+102},{y+54} L{x+w-8},{y+54}" '
            f'fill="none" stroke="{CYAN}" stroke-width="2" stroke-linecap="round"/>'
        )
        nadir = f'<circle cx="{x+79}" cy="{y+73}" r="2.6" fill="{GOLD}"/>'
        # 3 expert confidence bars + softmax gate
        exps = [("CNN", 22, "#38bdf8"), ("TRF", 28, "#818cf8"), ("PHY", 19, GOLD)]
        ebars = ""
        bx = x + 10
        for elabel, bw, ecol in exps:
            anim = "" if static else f'<animate attributeName="width" values="{bw*0.7:.0f};{bw};{bw*0.85:.0f};{bw*0.7:.0f}" dur="3.4s" repeatCount="indefinite"/>'
            ebars += (
                f'<rect x="{bx}" y="{y+87}" width="28" height="4.5" rx="2" fill="#111a2e"/>'
                f'<rect x="{bx}" y="{y+87}" width="{bw}" height="4.5" rx="2" fill="{ecol}">{anim}</rect>'
                f'<text x="{bx+14}" y="{y+102}" fill="{SILVER}" font-family="{MONO}" font-size="6.4" text-anchor="middle">{elabel}</text>'
            )
            bx += 34
        gate = (
            f'<rect x="{x+w-44}" y="{y+84}" width="36" height="17" rx="4" fill="#172554" stroke="{GOLD}" stroke-width="0.9"/>'
            f'<text x="{x+w-26}" y="{y+95.5}" fill="{GOLD}" font-family="{MONO}" font-size="6.8" font-weight="700" text-anchor="middle">MoE &#963;</text>'
        )
        return bg + grid + hdr + star + transit_dot + dots + curve + nadir + ebars + gate

    if kind == "omniroute":
        # limitless-claude: Claude CLI -> OmniRoute :20128 -> 6 Tiers / 429 Failover + <350ms trace
        hdr = (
            f'<text x="{x+7}" y="{y+12.5}" fill="{GOLD}" font-family="{MONO}" font-size="6.8">OMNIROUTE :20128</text>'
            f'<text x="{x+w-7}" y="{y+12.5}" fill="{CYAN}" font-family="{MONO}" font-size="6.6" text-anchor="end">6 TIERS</text>'
        )
        gx, gy = x + 28, y + 54
        tiers = [
            (x + 118, y + 32, GOLD, "T1 PRO", True),
            (x + 122, y + 54, "#ef4444", "T2 429", False),
            (x + 118, y + 76, CYAN, "T3 FAST", True),
        ]
        paths = ""
        for idx, (nx, ny, ncol, tname, ok) in enumerate(tiers):
            dash = ' stroke-dasharray="2.5 2.5"' if not ok else ""
            scol = "#ef4444" if not ok else CYAN
            paths += f'<path d="M{gx},{gy} C{gx+36},{gy} {nx-38},{ny} {nx},{ny}" fill="none" stroke="{scol}" stroke-opacity="{0.48 if not ok else 0.78}" stroke-width="1.4"{dash}/>'
            paths += f'<circle cx="{nx}" cy="{ny}" r="4.2" fill="{ncol}"/>'
            paths += f'<text x="{nx+7}" y="{ny+2.5}" fill="{SILVER if ok else "#fca5a5"}" font-family="{MONO}" font-size="6.4">{tname}</text>'
        # Curved gold cascade bypass from 429 -> T3
        paths += f'<path d="M{x+122},{y+59} Q{x+133},{y+68} {x+123},{y+75}" fill="none" stroke="{GOLD}" stroke-width="1.4" stroke-dasharray="2 2"/>'
        tracers = ""
        if not static:
            tracers = (
                f'<circle r="2.7" fill="{GOLD}">'
                f'<animateMotion dur="2.1s" repeatCount="indefinite" path="M{gx},{gy} C{gx+36},{gy} {x+80},{y+32} {x+118},{y+32}"/>'
                f'</circle>'
                f'<circle r="2.5" fill="{CYAN}">'
                f'<animateMotion dur="2.1s" begin="-1.0s" repeatCount="indefinite" path="M{gx},{gy} C{gx+36},{gy} {x+80},{y+76} {x+118},{y+76}"/>'
                f'</circle>'
            )
        # Latency sparkline at bottom
        spark = (
            f'<polyline points="{x+10},{y+100} {x+24},{y+96} {x+36},{y+102} {x+50},{y+93} {x+64},{y+98} {x+78},{y+94}" fill="none" stroke="#34d399" stroke-width="1.2"/>'
            f'<text x="{x+w-7}" y="{y+102}" fill="{MUTED}" font-family="{MONO}" font-size="6.6" text-anchor="end">failover &lt;350ms</text>'
        )
        return (
            bg + grid + hdr + paths + tracers
            + f'<circle cx="{gx}" cy="{gy}" r="9" fill="{GOLD}" opacity="0.2"/>'
            + f'<circle cx="{gx}" cy="{gy}" r="6.2" fill="{GOLD}"/>'
            + f'<text x="{gx}" y="{gy+16}" fill="{SILVER}" font-family="{MONO}" font-size="6.4" text-anchor="middle">GATEWAY</text>'
            + spark
        )

    if kind == "controlplane":
        # orchestra-workflow: Endurance rotating docking ring + pulsing ORCH 5.5 hub + 5 host LEDs
        hdr = (
            f'<text x="{x+7}" y="{y+12.5}" fill="#a5b4fc" font-family="{MONO}" font-size="6.8">ORCHESTRA v5.5</text>'
            f'<text x="{x+w-7}" y="{y+12.5}" fill="{GOLD}" font-family="{MONO}" font-size="6.6" text-anchor="end">SHA256 SYNC</text>'
        )
        hx, hy = x + w * 0.5, y + 60
        rot_ring = (
            f'<circle cx="{hx}" cy="{hy}" r="28" fill="none" stroke="#6366f1" stroke-opacity="0.45" stroke-width="1" stroke-dasharray="3 4">'
            + ("" if static else f'<animateTransform attributeName="transform" type="rotate" from="0 {hx} {hy}" to="360 {hx} {hy}" dur="16s" repeatCount="indefinite"/>')
            + '</circle>'
        )
        hosts = [(-50, -18, "CUR", 0.0), (50, -18, "CLD", 0.4), (-50, 20, "AGY", 0.8), (50, 20, "CDX", 1.2), (0, -30, "JCD", 1.6)]
        spokes = ""
        for dx, dy, hcode, dly in hosts:
            tx, ty = hx + dx, hy + dy
            spokes += f'<line x1="{hx}" y1="{hy}" x2="{tx}" y2="{ty}" stroke="#6366f1" stroke-width="1.3" stroke-opacity="0.72"/>'
            spokes += f'<rect x="{tx-13}" y="{ty-7.5}" width="26" height="15" rx="3.5" fill="#0f172a" stroke="#818cf8" stroke-width="0.85"/>'
            spokes += f'<text x="{tx-2}" y="{ty+2.3}" fill="{INK}" font-family="{MONO}" font-size="6.3" font-weight="700" text-anchor="middle">{hcode}</text>'
            led_anim = "" if static else f'<animate attributeName="opacity" values="0.3;1;0.3" dur="2.2s" begin="{dly}s" repeatCount="indefinite"/>'
            spokes += f'<circle cx="{tx+9}" cy="{ty-3}" r="1.5" fill="#34d399">{led_anim}</circle>'
        ripple = ""
        if not static:
            ripple = (
                f'<circle cx="{hx}" cy="{hy}" r="8" fill="none" stroke="{GOLD}" stroke-width="1.3">'
                f'<animate attributeName="r" values="8;34" dur="2.6s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.88;0" dur="2.6s" repeatCount="indefinite"/>'
                f'</circle>'
            )
        ftr = f'<text x="{x+w/2}" y="{y+105}" fill="{MUTED}" font-family="{MONO}" font-size="6.5" text-anchor="middle">1 contract &#8594; 5 IDE adapters</text>'
        return (
            bg + grid + hdr + rot_ring + spokes + ripple
            + f'<circle cx="{hx}" cy="{hy}" r="9" fill="{GOLD}" opacity="0.22"/>'
            + f'<circle cx="{hx}" cy="{hy}" r="6.8" fill="{GOLD}"/>'
            + ftr
        )

    # XplainAI: Chunk bounding-box scanner + EGI 2.0 3D constellation
    hdr = (
        f'<text x="{x+7}" y="{y+12.5}" fill="#34d399" font-family="{MONO}" font-size="6.8">EGI 2.0 &#183; 97.6%</text>'
        f'<text x="{x+w-7}" y="{y+12.5}" fill="{MUTED}" font-family="{MONO}" font-size="6.6" text-anchor="end">3D GRAPH</text>'
    )
    # Left mini document chunk bounding box + sweeping laser line
    doc = (
        f'<rect x="{x+10}" y="{y+30}" width="30" height="42" rx="3" fill="#0b1325" stroke="#334155" stroke-width="0.9"/>'
        f'<rect x="{x+14}" y="{y+36}" width="22" height="4" rx="1" fill="#34d399" opacity="0.6"/>'
        f'<rect x="{x+14}" y="{y+44}" width="18" height="4" rx="1" fill="{CYAN}" opacity="0.5"/>'
        f'<rect x="{x+14}" y="{y+52}" width="22" height="4" rx="1" fill="{GOLD}" opacity="0.7"/>'
        f'<rect x="{x+14}" y="{y+60}" width="15" height="4" rx="1" fill="#34d399" opacity="0.45"/>'
    )
    scan_y = y + 52
    laser = (
        f'<line x1="{x+9}" y1="{scan_y}" x2="{x+41}" y2="{scan_y}" stroke="{GOLD}" stroke-width="1.3"/>'
        if static
        else f'<line x1="{x+9}" x2="{x+41}" y1="{y+32}" y2="{y+32}" stroke="{GOLD}" stroke-width="1.4">'
             f'<animate attributeName="y1" values="{y+32};{y+69};{y+32}" dur="3.0s" repeatCount="indefinite"/>'
             f'<animate attributeName="y2" values="{y+32};{y+69};{y+32}" dur="3.0s" repeatCount="indefinite"/>'
             f'</line>'
    )
    # Right 3D knowledge constellation
    pts = [(x + 62, y + 68), (x + 86, y + 36), (x + 114, y + 52), (x + 140, y + 34), (x + 134, y + 76), (x + 92, y + 80)]
    edges = [(0, 1), (1, 2), (2, 3), (2, 4), (0, 5), (5, 2), (1, 3)]
    el = "".join(
        f'<line x1="{pts[a][0]}" y1="{pts[a][1]}" x2="{pts[b][0]}" y2="{pts[b][1]}" stroke="#34d399" stroke-opacity="0.55" stroke-width="1.25"/>'
        for a, b in edges
    )
    beam = f'<line x1="{x+40}" y1="{y+52}" x2="{pts[0][0]}" y2="{pts[0][1]}" stroke="{GOLD}" stroke-dasharray="2 2" stroke-width="1.1"/>'
    nl = "".join(
        f'<circle cx="{px}" cy="{py}" r="{5.0 if i == 2 else 3.4}" fill="{GOLD if i in (1,2) else "#34d399"}"/>'
        for i, (px, py) in enumerate(pts)
    )
    pulse_g = ""
    if not static:
        pulse_g = (
            f'<circle cx="{pts[2][0]}" cy="{pts[2][1]}" r="5" fill="none" stroke="#34d399" stroke-width="1.3">'
            f'<animate attributeName="r" values="5;19" dur="2.5s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.92;0" dur="2.5s" repeatCount="indefinite"/>'
            f'</circle>'
        )
    ftr = f'<text x="{x+w/2}" y="{y+105}" fill="{MUTED}" font-family="{MONO}" font-size="6.5" text-anchor="middle">chunks &#8594; claims &#8594; verified graph</text>'
    return bg + grid + hdr + doc + laser + beam + el + nl + pulse_g + ftr


def render_moon_card(moon: dict, static: bool) -> str:
    w, h = 434, 214
    idx = moon["index"]
    total_w = 440
    offset_x = 6 if idx % 2 == 0 else 0
    lang = moon["language"]
    repo = moon["name"]
    pt = PLANET_THEMES.get(repo, {"c1": "#bae6fd", "c2": "#38bdf8", "c3": "#0f172a", "glow": "#38bdf8", "icon": "exoplanet"})
    lmeta = LANG_META.get(lang, {"color": "#64748b"})

    css = """
    @keyframes fadeUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
    .mcard { opacity: 0; animation: fadeUp 0.65s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .mcard { animation: none !important; opacity: 1 !important; transform: none !important; } }
    """
    if static:
        css += ".mcard{animation:none!important;opacity:1!important;transform:none!important}"

    lines = textwrap.wrap(moon["description"], width=33)[:4]
    desc_svg = "".join(
        f'<text x="22" y="{88 + i * 17.5}" fill="{SILVER}" font-family="{SANS}" font-size="12.2">{escape(line)}</text>'
        for i, line in enumerate(lines)
    )

    star_icon = f'<path d="M27,178.5 l1.7,3.4 3.8,0.5 -2.7,2.7 0.6,3.8 -3.4,-1.8 -3.4,1.8 0.6,-3.8 -2.7,-2.7 3.8,-0.5z" fill="{GOLD}"/>'
    fork_icon = (
        f'<g stroke="{MUTED}" stroke-width="1.35" fill="none">'
        f'<circle cx="69" cy="179.5" r="1.8"/><circle cx="76" cy="179.5" r="1.8"/><circle cx="72.5" cy="188" r="1.8"/>'
        f'<path d="M69,181.3 v2.2 c0,1.5 3.5,1.5 3.5,2.7 M76,181.3 v2.2 c0,1.5 -3.5,1.5 -3.5,2.7"/>'
        f'</g>'
    )

    delay = 0.08 * idx
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h}" viewBox="0 0 {total_w} {h}" role="img" aria-label="Planet 0{idx}: {escape(repo)}">',
        f'<style>{css}</style>',
        f'<defs>'
        f'<radialGradient id="mp{idx}" cx="32%" cy="28%" r="72%">'
        f'<stop offset="0%" stop-color="{pt["c1"]}"/><stop offset="55%" stop-color="{pt["c2"]}"/><stop offset="100%" stop-color="{pt["c3"]}"/>'
        f'</radialGradient></defs>',
        f'<g transform="translate({offset_x},0)">',
        f'<g class="mcard" style="animation-delay:{delay:.2f}s">',
        card_shell(w, h, 14, f"mbg{idx}", 32, 800 + idx, "82%", "22%", static=static),
        f'<text x="22" y="34" fill="{GOLD}" font-family="{MONO}" font-size="11" font-weight="600" letter-spacing="2.2">PLANET 0{idx}</text>',
        # Ringed mini project planet badge at top-right (matches galaxy planet!)
        f'<ellipse cx="390" cy="34" rx="28" ry="8.5" transform="rotate(-14 390 34)" fill="none" stroke="{pt["c1"]}" stroke-opacity="0.52" stroke-width="1.2"/>',
        f'<circle cx="390" cy="34" r="14" fill="url(#mp{idx})"/>',
        project_emblem(pt["icon"], 390.0, 34.0, 14.0),
        f'<text x="22" y="62" fill="{INK}" font-family="{SANS}" font-size="18.5" font-weight="700">{escape(repo)}</text>',
        desc_svg,
        hud_schematic(moon["kind"], 254, 62, 160, 114, static=static),
        star_icon,
        f'<text x="38" y="188" fill="{SILVER}" font-family="{MONO}" font-size="12">{moon["stars"]}</text>',
        fork_icon,
        f'<text x="83" y="188" fill="{SILVER}" font-family="{MONO}" font-size="12">{moon["forks"]}</text>',
        f'<circle cx="124" cy="184" r="4.5" fill="{lmeta["color"]}"/>',
        f'<text x="135" y="188" fill="{SILVER}" font-family="{SANS}" font-size="12">{escape(lang)}</text>',
        f'<text x="414" y="188" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="end">{escape(moon["pushed_at"])}</text>',
        '</g></g></svg>',
    ]
    return "".join(parts)


def render_planets(telemetry: dict, static: bool) -> str:
    langs = telemetry["languages"][:6]
    row_h = 34
    top_pad = 64
    h = top_pad + len(langs) * row_h + 32
    w = 880

    css = """
    @keyframes barGrow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
    .bar { transform-box: fill-box; transform-origin: left center; animation: barGrow 0.9s cubic-bezier(.2,.8,.2,1) both; }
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
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Verified Source Code Stack">',
        f'<style>{css}</style>',
        card_shell(w, h, 14, "plbg", 66, 912, "28%", "28%", static=static),
        f'<defs>{"".join(grad_defs)}</defs>',
        f'<text x="28" y="36" fill="{GOLD}" font-family="{MONO}" font-size="11.5" font-weight="600" letter-spacing="2.4">MOONS &#183; VERIFIED CODEBASE MASS</text>',
        f'<text x="{w - 28}" y="36" fill="{MUTED}" font-family="{MONO}" font-size="11" text-anchor="end">{telemetry["total_authored_files"]} authored files across {telemetry["public_repos"]} repos</text>',
    ]

    bar_x = 228
    bar_max_w = 510
    max_pct = max((l["percent"] for l in langs), default=30.0)

    for idx, lang in enumerate(langs):
        name = lang["name"]
        pct = lang["percent"]
        pct_int = lang["percent_int"]
        files = lang.get("files", 0)
        ry = top_pad + idx * row_h

        parts.append(lang_badge(name, 38, ry + 11, r=10.5))
        parts.append(f'<text x="58" y="{ry + 16}" fill="{INK}" font-family="{SANS}" font-size="13.5" font-weight="600">{escape(name)}</text>')
        parts.append(f'<rect x="{bar_x}" y="{ry + 5}" width="{bar_max_w}" height="12" rx="6" fill="#0d1527" stroke="#182338" stroke-width="0.6"/>')
        fill_w = max(14.0, (pct / max(max_pct, 1.0)) * bar_max_w * 0.90)
        delay = 0.08 * idx
        parts.append(
            f'<rect class="bar" x="{bar_x}" y="{ry + 5}" width="{fill_w:.1f}" height="12" rx="6" '
            f'fill="url(#lbar{idx})" style="animation-delay:{delay:.2f}s"/>'
        )
        parts.append(f'<text x="{w - 80}" y="{ry + 15.5}" fill="{MUTED}" font-family="{MONO}" font-size="11" text-anchor="end">{files} files</text>')
        parts.append(f'<text x="{w - 28}" y="{ry + 16}" fill="{SILVER}" font-family="{MONO}" font-size="12.5" font-weight="600" text-anchor="end">{pct_int}%</text>')

    parts.append(
        f'<text x="28" y="{h - 12}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">'
        f'verified directly from repo trees &#183; excludes vendored skills, lockfiles &amp; notebook plot outputs</text>'
    )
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
    w, h = 880, 272
    days = contrib["days"]
    # Interstellar palette: Void Navy -> Deep Space Indigo -> Sapphire -> Cyan -> Gargantua Gold
    palette = ["#0b1326", "#1e3a8a", "#0284c7", "#38bdf8", "#f3b93f"]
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

    pad_x = 28
    left_lbl_w = 28
    grid_x = pad_x + left_lbl_w
    grid_y = 84
    cell = 9.0
    gap = 2.2
    step = cell + gap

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
        card_shell(w, h, 14, "logbg", 78, 1024, "25%", "55%", static=static),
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
            stroke = ' stroke="#18243a" stroke-width="0.6"' if lvl == 0 else ""
            parts.append(
                f'<rect class="hc" x="{gx:.1f}" y="{gy:.1f}" width="{cell}" height="{cell}" rx="2.2" '
                f'fill="{palette[lvl]}"{stroke} style="animation-delay:{delay:.3f}s">'
                f'<title>{date_s}: {count} contribution{plural}</title></rect>'
            )

    leg_y = grid_y + 7 * step + 14
    leg_right = grid_x + len(grid) * step - gap - 30
    parts.append(f'<text x="{leg_right - 74:.1f}" y="{leg_y + 8}" fill="{MUTED}" font-family="{MONO}" font-size="9.5" text-anchor="end">Less</text>')
    lx = leg_right - 66
    for col in palette:
        parts.append(f'<rect x="{lx:.1f}" y="{leg_y}" width="9" height="9" rx="2" fill="{col}"/>')
        lx += 11.5
    parts.append(f'<text x="{lx + 4:.1f}" y="{leg_y + 8}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">More</text>')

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


def render_arcade(contrib: dict, static: bool) -> str:
    """ENDURANCE: CONTRIBUTION SWEEP — animated spacecraft harvesting real GitHub commit nodes."""
    w, h = 880, 214
    grid = build_contrib_grid(contrib["days"])

    pad_x = 28
    grid_x = 58
    grid_y = 86
    cell = 11.2
    gap = 3.2
    step = cell + gap
    sweep_dur = 12.0

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Endurance Contribution Sweep Arcade Game">',
        card_shell(w, h, 14, "arcbg", 74, 3072, "50%", "35%", static=static),
        f'<text x="{pad_x}" y="32" fill="{GOLD}" font-family="{MONO}" font-size="11.5" font-weight="600" letter-spacing="2.4">'
        f'ENDURANCE SWEEP &#183; CONTRIBUTION ARCADE</text>',
        f'<text x="{w - pad_x}" y="32" fill="{SILVER}" font-family="{MONO}" font-size="10.5" text-anchor="end">'
        f'SCORE <tspan fill="{GOLD}" font-weight="700">{contrib["total_contributions"]:,}</tspan> NODES'
        f'  &#183;  STREAK <tspan fill="{CYAN}" font-weight="700">{contrib["longest_streak"]["length"]}D</tspan></text>',
    ]

    ship_y = 58
    x_start = grid_x - 16
    x_end = grid_x + len(grid) * step + 12

    for ci, column in enumerate(grid):
        gx = grid_x + ci * step
        frac = ci / max(1, len(grid) - 1)
        for ri, cdata in enumerate(column):
            if cdata is None:
                continue
            date_s, count, lvl = cdata
            gy = grid_y + ri * step
            if count == 0:
                parts.append(f'<rect x="{gx:.1f}" y="{gy:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="#091020" stroke="#152035" stroke-width="0.6"/>')
            elif static:
                parts.append(f'<rect x="{gx:.1f}" y="{gy:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="#f3b93f"/>')
            else:
                # Synchronized SMIL fill cycle so cells flash white -> gold right when Endurance passes ci
                t_hit = max(0.04, min(0.88, frac * 0.92 + ri * 0.004))
                t_flash = min(0.92, t_hit + 0.03)
                t_gold = min(0.95, t_hit + 0.07)
                t_reset = 0.98
                parts.append(
                    f'<rect x="{gx:.1f}" y="{gy:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="#1e3a8a">'
                    f'<animate attributeName="fill" values="#1e3a8a;#1e3a8a;#fffdf1;#f3b93f;#f3b93f;#1e3a8a" '
                    f'keyTimes="0;{t_hit:.3f};{t_flash:.3f};{t_gold:.3f};{t_reset:.3f};1" '
                    f'dur="{sweep_dur}s" repeatCount="indefinite"/>'
                    f'</rect>'
                )

    # Endurance spinning ring ship + pulsing vertical photon sweep beam
    beam_anim = "" if static else '<animate attributeName="opacity" values="0.35;0.95;0.35" dur="0.6s" repeatCount="indefinite"/>'
    ring_anim = "" if static else '<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="6s" repeatCount="indefinite"/>'
    ship_svg = (
        f'<line x1="0" y1="9" x2="0" y2="112" stroke="{GOLD}" stroke-width="1.6" stroke-dasharray="4 3" opacity="0.75">{beam_anim}</line>'
        f'<circle cx="0" cy="0" r="11" fill="none" stroke="{INK}" stroke-width="2" stroke-dasharray="3.2 2.2">{ring_anim}</circle>'
        f'<circle cx="0" cy="0" r="4.6" fill="{GOLD}"/>'
        f'<circle cx="-13" cy="0" r="2.2" fill="{CYAN}"/>'
    )
    if static:
        parts.append(f'<g transform="translate({grid_x + 42 * step:.1f},{ship_y})">{ship_svg}</g>')
    else:
        parts.append(
            f'<g>{ship_svg}'
            f'<animateMotion dur="{sweep_dur}s" repeatCount="indefinite" path="M{x_start},{ship_y} L{x_end},{ship_y}"/>'
            f'</g>'
        )

    parts.append(
        f'<text x="{pad_x}" y="{h - 10}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">'
        f'live svg patrol over 53 weeks of commits &#183; open the explorer below for exact daily/monthly counts</text>'
    )
    parts.append('</svg>')
    return "".join(parts)


def render_rhythm(telemetry: dict, contrib: dict, static: bool) -> str:
    w, h = 880, 250
    cadence = telemetry.get("cadence", {})
    hours = cadence.get("ist_hours") or [0] * 24
    weekdays = cadence.get("weekdays") or [{"day": d, "count": 0} for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]]
    sampled = cadence.get("commits_sampled", 0)
    peak_hr = cadence.get("peak_hour_ist", 0)
    night_commits = cadence.get("night_commits", 0)
    top_day = cadence.get("top_day", "Tue")

    css = """
    @keyframes barUp { from { transform: scaleY(0); } to { transform: scaleY(1); } }
    .wbar { transform-box: fill-box; transform-origin: center bottom; animation: barUp 0.8s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .wbar { animation: none !important; transform: none !important; } }
    """
    if static:
        css = ".wbar { animation: none !important; transform: none !important; }"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="24-Hour Coding Cadence Polar Clock">',
        f'<style>{css}</style>',
        card_shell(w, h, 14, "rhybg", 68, 2048, "18%", "55%", static=static),
        f'<text x="28" y="34" fill="{GOLD}" font-family="{MONO}" font-size="11.5" font-weight="600" letter-spacing="2.4">SOLAR CADENCE &#183; 24H IST POLAR CLOCK</text>',
        f'<text x="{w - 28}" y="34" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="end">sampled across {sampled} commits (IST)</text>',
    ]

    pcx, pcy = 138.0, 144.0
    r_inner, r_outer = 24.0, 74.0
    max_h = max(hours) or 1

    for ring_r in (38, 56, 74):
        parts.append(f'<circle cx="{pcx}" cy="{pcy}" r="{ring_r}" fill="none" stroke="#1e293b" stroke-width="0.9" stroke-dasharray="2 4"/>')

    if not static:
        parts.append(
            f'<line x1="{pcx}" y1="{pcy}" x2="{pcx}" y2="{pcy - r_outer}" stroke="{GOLD}" stroke-opacity="0.34" stroke-width="1.3">'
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
        col = GOLD if hr == peak_hr else (CYAN if is_night else INDIGO)
        op = 0.30 + 0.70 * frac
        parts.append(
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
            f'stroke="{col}" stroke-width="{3.6 if cnt > 0 else 1.5}" stroke-linecap="round" opacity="{op:.2f}"/>'
        )

    for hr, lbl, dx, dy in [(0, "00h", 0, -83), (6, "06h", 86, 4), (12, "12h", 0, 91), (18, "18h", -88, 4)]:
        parts.append(f'<text x="{pcx + dx}" y="{pcy + dy}" fill="{MUTED}" font-family="{MONO}" font-size="9" text-anchor="middle">{lbl}</text>')
    parts.append(f'<circle cx="{pcx}" cy="{pcy}" r="18" fill="#040711" stroke="{FRAME}" stroke-width="1"/>')
    parts.append(f'<text x="{pcx}" y="{pcy + 3.5}" fill="{GOLD}" font-family="{MONO}" font-size="9.5" font-weight="700" text-anchor="middle">{peak_hr:02d}:00</text>')

    wx0 = 285
    wy_base = 194
    w_max_h = 98.0
    max_w = max((d["count"] for d in weekdays), default=1) or 1
    parts.append(f'<text x="{wx0}" y="68" fill="{SILVER}" font-family="{MONO}" font-size="10.5">WEEKDAY VELOCITY</text>')
    for idx, wd in enumerate(weekdays):
        bx = wx0 + idx * 46
        cnt = wd["count"]
        bh = max(6.0, (cnt / max_w) * w_max_h)
        by = wy_base - bh
        is_top = wd["day"] == top_day
        bcol = GOLD if is_top else "#3b82f6"
        delay = 0.06 * idx
        parts.append(f'<rect x="{bx}" y="{wy_base - w_max_h}" width="26" height="{w_max_h}" rx="5" fill="#0d1527"/>')
        parts.append(f'<rect class="wbar" x="{bx}" y="{by:.1f}" width="26" height="{bh:.1f}" rx="5" fill="{bcol}" style="animation-delay:{delay:.2f}s"/>')
        parts.append(f'<text x="{bx + 13}" y="{by - 6:.1f}" fill="{SILVER if is_top else MUTED}" font-family="{MONO}" font-size="9" text-anchor="middle">{cnt}</text>')
        parts.append(f'<text x="{bx + 13}" y="{wy_base + 16}" fill="{GOLD if is_top else MUTED}" font-family="{MONO}" font-size="10" text-anchor="middle">{wd["day"]}</text>')

    div_x = 636
    parts.append(f'<line x1="{div_x}" y1="54" x2="{div_x}" y2="{h - 24}" stroke="{FRAME}" stroke-width="1"/>')
    night_pct = round(night_commits * 100 / max(1, sampled))
    metrics = [
        ("PEAK FOCUS HOUR", f'{peak_hr:02d}:00 IST', GOLD),
        ("LATE-NIGHT SHARE (21-03h)", f'{night_commits} commits ({night_pct}%)', CYAN),
        ("PACE PER ACTIVE DAY", f'{contrib["avg_per_active_day"]} commits/day', INK),
    ]
    mx = div_x + 24
    my = 74
    for label, val, col in metrics:
        parts.append(f'<text x="{mx}" y="{my}" fill="{MUTED}" font-family="{MONO}" font-size="9.5" letter-spacing="1.6">{label}</text>')
        parts.append(f'<text x="{mx}" y="{my + 20}" fill="{col}" font-family="{SANS}" font-size="17" font-weight="700">{escape(val)}</text>')
        my += 56

    parts.append('</svg>')
    return "".join(parts)


def render_milestones(telemetry: dict, contrib: dict, static: bool) -> str:
    """Verified Highlights & GitHub Achievements strip."""
    w, h = 880, 122
    css = """
    @keyframes popIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }
    .ms { opacity: 0; animation: popIn 0.6s ease-out both; }
    @media (prefers-reduced-motion: reduce) { .ms { animation: none !important; opacity: 1 !important; transform: none !important; } }
    """
    if static:
        css = ".ms { animation: none !important; opacity: 1 !important; transform: none !important; }"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Highlights and Milestones">',
        f'<style>{css}</style>',
        card_shell(w, h, 14, "msbg", 42, 4096, "50%", "50%", static=static),
        f'<text x="28" y="28" fill="{GOLD}" font-family="{MONO}" font-size="10.5" font-weight="600" letter-spacing="2.4">TELEMETRY &#183; HIGHLIGHTS &amp; REACH</text>',
    ]

    cards = [
        ("ANNUAL COMMITS", f'{contrib["total_contributions"]:,}', f'{contrib["active_days"]} active days (1y)', GOLD),
        ("TESTED SYSTEMS", "97 + 247 green", "Limitless + XplainAI suites", CYAN),
        ("AUTHORED CODE", f'{telemetry["total_authored_files"]} files', "Python · TS · Go · JS · WebGL", "#a5b4fc"),
        ("GITHUB PROFILE", "Pro · Pull Shark", "YOLO · MIT-WPU Pune", "#34d399"),
    ]
    cw = 198
    gap = 10
    x0 = 28
    for idx, (k, val, sub, col) in enumerate(cards):
        cx = x0 + idx * (cw + gap)
        delay = 0.08 * idx
        parts.append(
            f'<g class="ms" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{cx}" y="42" width="{cw}" height="64" rx="9" fill="#050914" stroke="#1e2b44" stroke-width="0.9"/>'
            f'<text x="{cx + 14}" y="60" fill="{MUTED}" font-family="{MONO}" font-size="9" letter-spacing="1.4">{escape(k)}</text>'
            f'<text x="{cx + 14}" y="81" fill="{col}" font-family="{SANS}" font-size="16" font-weight="700">{escape(val)}</text>'
            f'<text x="{cx + 14}" y="97" fill="{SILVER}" font-family="{MONO}" font-size="9.5">{escape(sub)}</text>'
            f'</g>'
        )

    parts.append('</svg>')
    return "".join(parts)


def update_readme_interactive_log(contrib: dict) -> None:
    """Refresh the <!-- TELEMETRY:START --> ... <!-- TELEMETRY:END --> drawer in README.md."""
    if not os.path.exists(README_PATH):
        return
    txt = open(README_PATH, encoding="utf-8").read()
    if "<!-- TELEMETRY:START -->" not in txt or "<!-- TELEMETRY:END -->" not in txt:
        return

    active_months = [m for m in contrib.get("monthly", []) if m["total"] > 0]
    top_days = sorted(contrib.get("days", []), key=lambda d: (-d["count"], d["date"]))[:5]

    month_rows = "\n".join(
        f"| `{m['month']}` | `{m['total']}` commits |"
        for m in reversed(active_months)
    )
    peak_rows = "\n".join(
        f"| `{d['date']}` | `{d['count']}` commits |"
        for d in top_days if d["count"] > 0
    )

    block = (
        "<!-- TELEMETRY:START -->\n"
        "<details>\n"
        f"<summary><code>&#9654; Inspect daily &amp; monthly commit log ({contrib['total_contributions']:,} revolutions across {contrib['active_days']} active days)</code></summary>\n\n"
        "| Month | Commits |\n| --- | --- |\n"
        f"{month_rows}\n\n"
        "| Peak Date | Commits |\n| --- | --- |\n"
        f"{peak_rows}\n\n"
        f"<sub>Current streak: {contrib['current_streak']['length']} days &middot; "
        f"Longest streak: {contrib['longest_streak']['length']} days ({contrib['longest_streak']['start']} to {contrib['longest_streak']['end']})</sub>\n\n"
        "</details>\n"
        "<!-- TELEMETRY:END -->"
    )
    updated = re.sub(
        r"<!-- TELEMETRY:START -->.*?<!-- TELEMETRY:END -->",
        block,
        txt,
        flags=re.DOTALL,
    )
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)
    print(f"updated interactive telemetry drawer in {README_PATH}")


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
    write_svg("solar-arcade.svg", render_arcade(contrib, static))
    write_svg("solar-rhythm.svg", render_rhythm(telemetry, contrib, static))
    write_svg("solar-milestones.svg", render_milestones(telemetry, contrib, static))

    if not static:
        update_readme_interactive_log(contrib)


if __name__ == "__main__":
    main()
