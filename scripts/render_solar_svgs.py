#!/usr/bin/env python3
"""Render the living Solar System SVG suite for mahik504 from verified telemetry.

Generates self-contained animated SVGs in assets/:
  - solar-orbits.svg   (880x540)  Living animated galaxy: Sun portrait, revolving project
                                   planets, orbiting language moons, and streaking comets
  - solar-about.svg    (1020x808) "THE SUN" neofetch card matching portrait-ascii.svg scale
  - moon-01..04.svg    (440x192)  Flagship project cards with project-specific animated
                                   architecture schematics & live stars/forks
  - solar-planets.svg  (880x286)  Verified source-code language mass across authored files
  - solar-log.svg      (880x268)  53-week indigo->gold cosmic contribution heatmap & streaks
  - solar-rhythm.svg   (880x252)  24h IST polar commit clock & 7-day engineering cadence

Supports STATIC=1 env var for frozen end-state QA captures.
"""
from __future__ import annotations

import base64
import datetime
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
    "Python": {"color": "#3b82f6", "accent": "#f5c451", "text": "#ffffff", "short": "PY"},
    "TypeScript": {"color": "#3178c6", "accent": "#93c5fd", "text": "#ffffff", "short": "TS"},
    "Go": {"color": "#00add8", "accent": "#a5f3fc", "text": "#06202a", "short": "GO"},
    "JavaScript": {"color": "#f7df1e", "accent": "#fef08a", "text": "#0f172a", "short": "JS"},
    "HTML/CSS": {"color": "#e34f26", "accent": "#fdba74", "text": "#ffffff", "short": "WEB"},
    "Shell": {"color": "#22c55e", "accent": "#86efac", "text": "#052e16", "short": "SH"},
    "HTML": {"color": "#e34f26", "accent": "#fdba74", "text": "#ffffff", "short": "H5"},
}


def starfield(
    w: int,
    h: int,
    count: int,
    seed: int,
    min_y: int = 12,
    max_y_pad: int = 12,
    twinkle: bool = False,
    static: bool = False,
) -> str:
    rng = random.Random(seed)
    out = []
    for idx in range(count):
        x = rng.uniform(14, w - 14)
        y = rng.uniform(min_y, h - max_y_pad)
        r = rng.uniform(0.65, 1.55)
        op = rng.uniform(0.18, 0.72)
        color = "#f8fafc" if idx % 7 else "#fde68a"
        if twinkle and not static and idx % 9 == 0:
            dur = rng.uniform(2.8, 5.2)
            begin = rng.uniform(0.0, 2.5)
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{color}" opacity="{op:.2f}">'
                f'<animate attributeName="opacity" values="{op:.2f};0.10;{op:.2f}" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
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
    glow_cy: str = "20%",
    static: bool = False,
) -> str:
    return (
        f'<defs>'
        f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{BG_TOP}"/><stop offset="100%" stop-color="{BG_BOT}"/>'
        f'</linearGradient>'
        f'<radialGradient id="{grad_id}_g" cx="{glow_cx}" cy="{glow_cy}" r="65%">'
        f'<stop offset="0%" stop-color="#38bdf8" stop-opacity="0.065"/>'
        f'<stop offset="55%" stop-color="#6366f1" stop-opacity="0.03"/>'
        f'<stop offset="100%" stop-color="{BG_BOT}" stop-opacity="0"/>'
        f'</radialGradient>'
        f'</defs>'
        f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#{grad_id})"/>'
        f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#{grad_id}_g)"/>'
        f'{starfield(w, h, star_count, seed, twinkle=True, static=static)}'
        f'<rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="{rx}" fill="none" stroke="{FRAME}" stroke-width="1.2"/>'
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
    elif lang in ("HTML/CSS", "HTML"):
        s = r * 0.62
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}"/>'
            f'<polygon points="{cx-s*0.85:.1f},{cy-s*0.85:.1f} {cx+s*0.85:.1f},{cy-s*0.85:.1f} {cx+s*0.7:.1f},{cy+s*0.65:.1f} {cx:.1f},{cy+s*0.95:.1f} {cx-s*0.7:.1f},{cy+s*0.65:.1f}" fill="none" stroke="#fff" stroke-width="{max(1.2, r*0.1):.1f}"/>'
            f'<text x="{cx:.1f}" y="{cy + r*0.28:.1f}" fill="#fff" font-family="{SANS}" font-size="{r*0.68:.1f}" font-weight="800" text-anchor="middle">5</text>'
        )
    else:
        inner = (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}"/>'
            f'<text x="{cx:.1f}" y="{cy + r*0.28:.1f}" fill="{txt}" font-family="{MONO}" font-size="{r*0.72:.1f}" font-weight="700" text-anchor="middle">{escape(short)}</text>'
        )
    return (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 3:.1f}" fill="{col}" opacity="0.18"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#0b1120"/>'
        f'{inner}'
    )


def sun_portrait_b64() -> str:
    src = os.path.join(ASSETS, "source-photo.jpg")
    im = Image.open(src).convert("RGB")
    w, h = im.size
    crop_side = int(min(w, h) * 0.84)
    left = (w - crop_side) // 2
    top = int((h - crop_side) * 0.14)
    crop = im.crop((left, top, left + crop_side, top + crop_side)).resize((180, 180), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    crop.save(buf, format="JPEG", quality=88, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def render_orbits(telemetry: dict, contrib: dict, static: bool) -> str:
    """Living animated solar system: Van Gogh Sun, 6 orbiting project planets,
    spinning language moons around each planet, and 3 streaking push comets."""
    w, h = 880, 540
    cx, cy = 440.0, 274.0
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

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="Mahaveer Singh Gehlot Solar System: projects orbiting as planets with language moons">',
        f'<style>{css}</style>',
        card_shell(w, h, 14, "orbitbg", 170, 504, "50%", "50%", static=static),
        '<defs>',
        '<radialGradient id="sunCorona" cx="50%" cy="50%" r="50%">',
        '<stop offset="0%" stop-color="#fde68a" stop-opacity="0.62"/>',
        '<stop offset="42%" stop-color="#f59e0b" stop-opacity="0.24"/>',
        '<stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>',
        '</radialGradient>',
        '<radialGradient id="planetShade" cx="32%" cy="28%" r="70%">',
        '<stop offset="0%" stop-color="#ffffff" stop-opacity="0.34"/>',
        '<stop offset="55%" stop-color="#ffffff" stop-opacity="0"/>',
        '<stop offset="100%" stop-color="#000000" stop-opacity="0.48"/>',
        '</radialGradient>',
        '<clipPath id="sunClip"><circle cx="440" cy="274" r="39"/></clipPath>',
        f'<clipPath id="orbitCardClip"><rect width="{w}" height="{h}" rx="14"/></clipPath>',
        '<linearGradient id="cometTailGold" x1="0" y1="0" x2="1" y2="0">',
        '<stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>',
        '<stop offset="100%" stop-color="#f5c451" stop-opacity="0.95"/>',
        '</linearGradient>',
        '<linearGradient id="cometTailCyan" x1="0" y1="0" x2="1" y2="0">',
        '<stop offset="0%" stop-color="#818cf8" stop-opacity="0"/>',
        '<stop offset="100%" stop-color="#38bdf8" stop-opacity="0.95"/>',
        '</linearGradient>',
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

    # 6 concentric elliptical orbits (spaced cleanly clear of Sun corona even at 12/6 o'clock)
    orbit_radii = [
        (132, 74),
        (178, 98),
        (226, 122),
        (274, 146),
        (324, 172),
        (376, 198),
    ]
    for idx, (rx, ry) in enumerate(orbit_radii):
        x_start = cx - rx
        parts.append(
            f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx}" ry="{ry}" fill="none" '
            f'stroke="#334155" stroke-opacity="{0.56 - idx*0.05:.2f}" stroke-width="1.1" stroke-dasharray="2.5 5.5"/>'
        )
        parts.append(
            f'<path id="orbit{idx}" d="M{x_start:.1f},{cy:.1f} '
            f'a{rx},{ry} 0 1,0 {2*rx},0 a{rx},{ry} 0 1,0 {-2*rx},0" fill="none"/>'
        )

    # 3 streaking shooting comets (recent pushes) clipped cleanly inside the rounded card
    parts.append('<g clip-path="url(#orbitCardClip)">')
    comet_tracks = [
        ("M-120,86 L980,206", 12.5, -1.5, "cometTailGold", GOLD, 6.2),
        ("M-120,418 L980,278", 15.0, -6.5, "cometTailCyan", CYAN, -7.2),
        ("M-120,235 L980,445", 17.5, -11.0, "cometTailGold", "#a5b4fc", 10.8),
    ]
    for idx, (cpath, cdur, cbegin, tail_id, head_col, rot) in enumerate(comet_tracks):
        cname = comets[idx]["repo"] if idx < len(comets) else ""
        if static:
            sx, sy, srot = [(710, 108, 10), (145, 418, -10), (775, 425, 12)][idx]
            parts.append(
                f'<g transform="translate({sx},{sy}) rotate({srot})">'
                f'<polygon points="-72,-0.4 0,-2.3 0,2.3 -72,0.4" fill="url(#{tail_id})"/>'
                f'<circle cx="0" cy="0" r="3.2" fill="{head_col}"/>'
                f'<circle cx="0" cy="0" r="7" fill="{head_col}" opacity="0.25"/>'
                f'</g>'
            )
            if cname:
                parts.append(f'<text x="{sx + 10}" y="{sy + 4}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">{escape(cname)}</text>')
        else:
            parts.append(
                f'<g class="comet" style="animation-duration:{cdur}s;animation-delay:{cbegin}s">'
                f'<g transform="rotate({rot})">'
                f'<polygon points="-76,-0.4 0,-2.3 0,2.3 -76,0.4" fill="url(#{tail_id})"/>'
                f'<circle cx="0" cy="0" r="3.2" fill="{head_col}"/>'
                f'<circle cx="0" cy="0" r="7" fill="{head_col}" opacity="0.28"/>'
                f'</g>'
                f'<text x="10" y="-6" fill="{SILVER}" opacity="0.85" font-family="{MONO}" font-size="9">{escape(cname)}</text>'
                f'<animateMotion dur="{cdur}s" begin="{cbegin}s" repeatCount="indefinite" path="{cpath}"/>'
                f'</g>'
            )
    parts.append('</g>')

    # Center Sun + breathing corona + rotating solar ring + Van Gogh portrait
    if not static:
        parts.append(
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="90" fill="url(#sunCorona)">'
            f'<animate attributeName="r" values="86;98;86" dur="4.2s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.82;1;0.82" dur="4.2s" repeatCount="indefinite"/>'
            f'</circle>'
        )
        parts.append(
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="49" fill="none" stroke="{GOLD}" stroke-opacity="0.34" stroke-width="1.1" stroke-dasharray="3 5">'
            f'<animateTransform attributeName="transform" type="rotate" from="0 {cx:.0f} {cy:.0f}" to="360 {cx:.0f} {cy:.0f}" dur="40s" repeatCount="indefinite"/>'
            f'</circle>'
        )
    else:
        parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="90" fill="url(#sunCorona)"/>')
        parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="49" fill="none" stroke="{GOLD}" stroke-opacity="0.34" stroke-width="1.1" stroke-dasharray="3 5"/>')

    parts.append(
        f'<image href="data:image/jpeg;base64,{avatar_b64}" x="401" y="235" width="78" height="78" '
        f'clip-path="url(#sunClip)" preserveAspectRatio="xMidYMid slice"/>'
    )
    parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="39.5" fill="none" stroke="{GOLD}" stroke-width="2.5"/>')

    # Orbiting Project Planets with spinning Language Moons (hidden during first 0.35s SMIL layout tick)
    parts.append('<g class="planets-layer">')
    static_angles = [-155, -28, 35, 138, -95, 198]
    for idx, p in enumerate(planets):
        rx, ry = orbit_radii[idx]
        pr = p["radius"]
        pcol = p["color"]
        moons = p["moons"][:3]
        moon_tags = " \u00b7 ".join(LANG_META.get(m, {"short": m[:2].upper()})["short"] for m in moons)

        planet_body = []
        # Planet glow & shaded body
        planet_body.append(f'<circle r="{pr + 5:.1f}" fill="{pcol}" opacity="0.16"/>')
        if p.get("ring"):
            planet_body.append(
                f'<ellipse rx="{pr + 9:.1f}" ry="{pr * 0.36:.1f}" transform="rotate(-16)" '
                f'fill="none" stroke="{pcol}" stroke-opacity="0.55" stroke-width="1.3"/>'
            )
        planet_body.append(f'<circle r="{pr:.1f}" fill="{pcol}"/>')
        planet_body.append(f'<circle r="{pr:.1f}" fill="url(#planetShade)"/>')
        # Primary language code inside the planet sphere
        prim_short = LANG_META.get(moons[0], {"short": "OS"})["short"] if moons else "OS"
        planet_body.append(
            f'<text y="{pr * 0.28:.1f}" fill="#060913" font-family="{MONO}" font-size="{pr * 0.62:.1f}" '
            f'font-weight="800" text-anchor="middle">{escape(prim_short)}</text>'
        )

        # Spinning language moons orbiting THIS planet
        for m_i, m_lang in enumerate(moons):
            m_meta = LANG_META.get(m_lang, {"color": "#e2e8f0"})
            m_dist = pr + 9 + m_i * 6.5
            m_dur = 3.8 + m_i * 2.4
            m_angle = m_i * 115
            if static:
                rad_m = math.radians(m_angle)
                mx = m_dist * math.cos(rad_m)
                my = m_dist * math.sin(rad_m)
                planet_body.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="3.2" fill="{m_meta["color"]}" stroke="#060913" stroke-width="0.6"/>')
            else:
                planet_body.append(
                    f'<g>'
                    f'<animateTransform attributeName="transform" type="rotate" from="{m_angle}" to="{m_angle + 360}" dur="{m_dur:.1f}s" repeatCount="indefinite"/>'
                    f'<circle cx="{m_dist:.1f}" cy="0" r="3.3" fill="{m_meta["color"]}" stroke="#060913" stroke-width="0.7"/>'
                    f'</g>'
                )

        # Crisp upright project name + language moon tags below the planet
        planet_body.append(
            f'<text y="{pr + 15:.1f}" fill="{INK}" font-family="{SANS}" font-size="11.5" font-weight="600" '
            f'text-anchor="middle">{escape(p["label"])}</text>'
        )
        planet_body.append(
            f'<text y="{pr + 27:.1f}" fill="{MUTED}" font-family="{MONO}" font-size="9" '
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
    # Bottom bar with legend + moon color key
    parts.append(f'<text x="26" y="{h - 17}" fill="{MUTED}" font-family="{MONO}" font-size="10">github.com/{escape(telemetry["username"])}</text>')
    key_items = [("PY", "#3b82f6"), ("TS", "#3178c6"), ("GO", "#00add8"), ("JS", "#f7df1e"), ("WEB", "#e34f26")]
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
    """THE SUN neofetch panel — sharp, real engineering facts, zero cheap hackathon hype."""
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
        ("MIT-WPU Pune", "#1e293b", SILVER),
        ("ML + Systems", "#172554", "#93c5fd"),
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


def moon_schematic(kind: str, x: float, y: float, w: float, h: float, static: bool) -> str:
    """Accurate, animated architectural diagram matching each flagship repo's core idea."""
    box = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#050811" stroke="#1e293b" stroke-width="1"/>'

    if kind == "evomoe":
        # AstroVerse: Transiting exoplanet crosses host star -> folded PDCSAP dip -> 3 experts (CNN/TRF/PHY) -> Softmax
        star_x, star_y = x + 62, y + 16
        planet_el = (
            f'<circle cx="{star_x}" cy="{star_y}" r="2.6" fill="#050811" stroke="{CYAN}" stroke-width="0.9"/>'
            if static
            else f'<circle cy="{star_y}" r="2.7" fill="#050811" stroke="{CYAN}" stroke-width="0.9">'
                 f'<animate attributeName="cx" values="{star_x - 18};{star_x + 18};{star_x - 18}" dur="4.2s" repeatCount="indefinite"/>'
                 f'</circle>'
        )
        curve = (
            f'<path d="M{x+10},{y+36} L{x+45},{y+36} Q{x+52},{y+36} {x+56},{y+52} Q{x+62},{y+60} {x+68},{y+52} Q{x+72},{y+36} {x+79},{y+36} L{x+w-10},{y+36}" '
            f'fill="none" stroke="{CYAN}" stroke-width="1.9" stroke-linecap="round"/>'
        )
        # 3 experts -> softmax bar
        experts = [("CNN", 13, "#38bdf8"), ("TRF", 18, "#818cf8"), ("PHY", 12, GOLD)]
        exp_svg = ""
        ex = x + 10
        for elabel, ew, ecol in experts:
            exp_svg += (
                f'<rect x="{ex}" y="{y+61}" width="{ew}" height="4.5" rx="2" fill="{ecol}" opacity="0.9"/>'
                f'<text x="{ex + ew/2}" y="{y+75}" fill="{MUTED}" font-family="{MONO}" font-size="6.4" text-anchor="middle">{elabel}</text>'
            )
            ex += ew + 6
        exp_svg += f'<text x="{x+w-10}" y="{y+75}" fill="{GOLD}" font-family="{MONO}" font-size="6.4" text-anchor="end">&#8594; MoE</text>'
        return (
            box
            + f'<circle cx="{star_x}" cy="{star_y}" r="7.5" fill="{GOLD}" opacity="0.92"/>'
            + f'<circle cx="{star_x}" cy="{star_y}" r="11" fill="{GOLD}" opacity="0.18"/>'
            + planet_el
            + curve
            + exp_svg
        )

    if kind == "omniroute":
        # limitless-claude: Claude CLI -> OmniRoute :20128 -> 6 model tiers + automated 429 cascade failover
        gx, gy = x + 22, y + 36
        t_nodes = [(x + 98, y + 16, GOLD, True), (x + 104, y + 36, "#ef4444", False), (x + 98, y + 56, CYAN, True)]
        paths = ""
        for i, (nx, ny, ncol, ok) in enumerate(t_nodes):
            dash = ' stroke-dasharray="3 3"' if not ok else ""
            stroke_c = "#ef4444" if not ok else "#38bdf8"
            paths += f'<path id="rp{i}" d="M{gx},{gy} C{gx+30},{gy} {nx-30},{ny} {nx},{ny}" fill="none" stroke="{stroke_c}" stroke-opacity="{0.45 if not ok else 0.72}" stroke-width="1.4"{dash}/>'
            paths += f'<circle cx="{nx}" cy="{ny}" r="4" fill="{ncol}"/>'
        # Failover bypass arc from 429 node down to healthy tier
        paths += f'<path d="M{x+104},{y+40} Q{x+114},{y+48} {x+102},{y+55}" fill="none" stroke="{GOLD}" stroke-width="1.3" stroke-dasharray="2 2"/>'
        pulse = ""
        if not static:
            pulse = (
                f'<circle r="2.6" fill="{GOLD}">'
                f'<animateMotion dur="2.4s" repeatCount="indefinite" path="M{gx},{gy} C{gx+30},{gy} {x+68},{y+16} {x+98},{y+16}"/>'
                f'</circle>'
                f'<circle r="2.4" fill="{CYAN}">'
                f'<animateMotion dur="2.4s" begin="-1.2s" repeatCount="indefinite" path="M{gx},{gy} C{gx+30},{gy} {x+68},{y+56} {x+98},{y+56}"/>'
                f'</circle>'
            )
        return (
            box
            + paths
            + pulse
            + f'<circle cx="{gx}" cy="{gy}" r="6.5" fill="{GOLD}"/>'
            + f'<text x="{gx}" y="{gy+15}" fill="{MUTED}" font-family="{MONO}" font-size="6.8" text-anchor="middle">:20128</text>'
            + f'<text x="{x+w-9}" y="{y+76}" fill="{MUTED}" font-family="{MONO}" font-size="7.2" text-anchor="end">429 &#8594; sub-2s tier</text>'
        )

    if kind == "controlplane":
        # orchestra-workflow: 1 contract kernel compiling hash-synced adapters to 5 hosts
        hx, hy = x + w / 2, y + 34
        hosts = [(-42, -16, "CUR"), (42, -16, "CLD"), (-42, 16, "AGY"), (42, 16, "CDX"), (0, -23, "JCD")]
        spokes = ""
        for dx, dy, hcode in hosts:
            tx, ty = hx + dx, hy + dy
            spokes += f'<line x1="{hx}" y1="{hy}" x2="{tx}" y2="{ty}" stroke="#6366f1" stroke-width="1.3" stroke-opacity="0.7"/>'
            spokes += f'<rect x="{tx-11}" y="{ty-6.5}" width="22" height="13" rx="3.5" fill="#1e1b4b" stroke="#818cf8" stroke-width="0.8"/>'
            spokes += f'<text x="{tx}" y="{ty+2.4}" fill="#e0e7ff" font-family="{MONO}" font-size="6.3" font-weight="700" text-anchor="middle">{hcode}</text>'
        ring_anim = ""
        if not static:
            ring_anim = (
                f'<circle cx="{hx}" cy="{hy}" r="7" fill="none" stroke="{GOLD}" stroke-width="1.3">'
                f'<animate attributeName="r" values="7;28" dur="2.6s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.85;0" dur="2.6s" repeatCount="indefinite"/>'
                f'</circle>'
            )
        return (
            box
            + spokes
            + ring_anim
            + f'<circle cx="{hx}" cy="{hy}" r="7.5" fill="{GOLD}"/>'
            + f'<text x="{x+w/2}" y="{y+75}" fill="{MUTED}" font-family="{MONO}" font-size="7.2" text-anchor="middle">1 contract &#8594; 5 IDE hosts</text>'
        )

    # XplainAI: Claim -> Atomic Propositions -> Bounding-Box Chunks -> EGI 2.0 3D Graph
    pts = [(x + 20, y + 48), (x + 48, y + 20), (x + 76, y + 32), (x + 102, y + 20), (x + 96, y + 54), (x + 58, y + 58)]
    edges = [(0, 1), (1, 2), (2, 3), (2, 4), (0, 5), (5, 2)]
    el = "".join(
        f'<line x1="{pts[a][0]}" y1="{pts[a][1]}" x2="{pts[b][0]}" y2="{pts[b][1]}" stroke="#34d399" stroke-opacity="0.55" stroke-width="1.3"/>'
        for a, b in edges
    )
    nl = "".join(
        f'<circle cx="{px}" cy="{py}" r="{4.5 if i == 2 else 3.2}" fill="{GOLD if i in (1,2) else "#34d399"}"/>'
        for i, (px, py) in enumerate(pts)
    )
    pulse_g = ""
    if not static:
        pulse_g = (
            f'<circle cx="{pts[2][0]}" cy="{pts[2][1]}" r="5" fill="none" stroke="#34d399" stroke-width="1.2">'
            f'<animate attributeName="r" values="5;16" dur="2.4s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.9;0" dur="2.4s" repeatCount="indefinite"/>'
            f'</circle>'
        )
    return (
        box
        + el
        + nl
        + pulse_g
        + f'<text x="{x+w/2}" y="{y+75}" fill="{MUTED}" font-family="{MONO}" font-size="7.2" text-anchor="middle">claim &#8594; chunk &#8594; EGI graph</text>'
    )


def render_moon_card(moon: dict, static: bool) -> str:
    w, h = 434, 192
    idx = moon["index"]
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
        f'<text x="24" y="{85 + i * 17}" fill="{SILVER}" font-family="{SANS}" font-size="12.3">{escape(line)}</text>'
        for i, line in enumerate(lines)
    )

    star_icon = f'<path d="M29,156.5 l1.7,3.4 3.8,0.5 -2.7,2.7 0.6,3.8 -3.4,-1.8 -3.4,1.8 0.6,-3.8 -2.7,-2.7 3.8,-0.5z" fill="{GOLD}"/>'
    fork_icon = (
        f'<g stroke="{MUTED}" stroke-width="1.35" fill="none">'
        f'<circle cx="71" cy="157.5" r="1.8"/><circle cx="78" cy="157.5" r="1.8"/><circle cx="74.5" cy="166" r="1.8"/>'
        f'<path d="M71,159.3 v2.2 c0,1.5 3.5,1.5 3.5,2.7 M78,159.3 v2.2 c0,1.5 -3.5,1.5 -3.5,2.7"/>'
        f'</g>'
    )

    delay = 0.08 * idx
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h}" viewBox="0 0 {total_w} {h}" role="img" aria-label="Planet 0{idx}: {escape(moon["name"])}">',
        f'<style>{css}</style>',
        f'<g transform="translate({offset_x},0)">',
        f'<g class="mcard" style="animation-delay:{delay:.2f}s">',
        card_shell(w, h, 14, f"mbg{idx}", 28, 800 + idx, "80%", "22%", static=static),
        f'<text x="24" y="34" fill="{GOLD}" font-family="{MONO}" font-size="11" font-weight="600" letter-spacing="2.2">PLANET 0{idx}</text>',
        f'<ellipse cx="390" cy="34" rx="28" ry="8.5" transform="rotate(-14 390 34)" fill="none" stroke="{SILVER}" stroke-opacity="0.45" stroke-width="1.2"/>',
        lang_badge(lang, 390, 34, r=13.5),
        f'<text x="24" y="62" fill="{INK}" font-family="{SANS}" font-size="18.5" font-weight="700">{escape(moon["name"])}</text>',
        desc_svg,
        moon_schematic(moon["kind"], 288, 66, 124, 82, static=static),
        star_icon,
        f'<text x="40" y="166" fill="{SILVER}" font-family="{MONO}" font-size="12">{moon["stars"]}</text>',
        fork_icon,
        f'<text x="85" y="166" fill="{SILVER}" font-family="{MONO}" font-size="12">{moon["forks"]}</text>',
        f'<circle cx="126" cy="162" r="4.5" fill="{meta["color"]}"/>',
        f'<text x="137" y="166" fill="{SILVER}" font-family="{SANS}" font-size="12">{escape(lang)}</text>',
        f'<text x="410" y="166" fill="{MUTED}" font-family="{MONO}" font-size="10.5" text-anchor="end">{escape(moon["pushed_at"])}</text>',
        '</g></g></svg>',
    ]
    return "".join(parts)


def render_planets(telemetry: dict, static: bool) -> str:
    """Verified language distribution computed strictly from authored source files."""
    langs = telemetry["languages"][:6]
    row_h = 34
    top_pad = 64
    h = top_pad + len(langs) * row_h + 30
    w = 880

    css = """
    @keyframes barGrow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
    .bar { transform-box: fill-box; transform-origin: left center; animation: barGrow 0.9s cubic-bezier(.2,.8,.2,1) both; }
    @media (prefers-reduced-motion: reduce) { .bar { animation: none !important; transform: none !important; } }
    """
    if static:
        css += ".bar{animation:none!important;transform:none!important}"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Verified Source Code Stack">',
        f'<style>{css}</style>',
        card_shell(w, h, 14, "plbg", 60, 912, "30%", "30%", static=static),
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
        meta = LANG_META.get(name, {"color": "#64748b", "text": "#fff", "short": name[:2].upper()})
        ry = top_pad + idx * row_h

        parts.append(lang_badge(name, 38, ry + 11, r=10.5))
        parts.append(f'<text x="58" y="{ry + 16}" fill="{INK}" font-family="{SANS}" font-size="13.5" font-weight="600">{escape(name)}</text>')

        parts.append(f'<rect x="{bar_x}" y="{ry + 5}" width="{bar_max_w}" height="12" rx="6" fill="#172033"/>')
        fill_w = max(14.0, (pct / max(max_pct, 1.0)) * bar_max_w * 0.90)
        delay = 0.08 * idx
        parts.append(
            f'<rect class="bar" x="{bar_x}" y="{ry + 5}" width="{fill_w:.1f}" height="12" rx="6" '
            f'fill="{meta["color"]}" style="animation-delay:{delay:.2f}s"/>'
        )
        parts.append(
            f'<text x="{w - 80}" y="{ry + 15.5}" fill="{MUTED}" font-family="{MONO}" font-size="11" text-anchor="end">{files} files</text>'
        )
        parts.append(
            f'<text x="{w - 28}" y="{ry + 16}" fill="{SILVER}" font-family="{MONO}" font-size="12.5" font-weight="600" text-anchor="end">{pct_int}%</text>'
        )

    parts.append(
        f'<text x="28" y="{h - 12}" fill="{MUTED}" font-family="{MONO}" font-size="9.5">'
        f'verified directly from repo trees &#183; excludes vendored skills, lockfiles &amp; notebook plot outputs</text>'
    )
    parts.append('</svg>')
    return "".join(parts)


def render_orbit_log(contrib: dict, static: bool) -> str:
    w, h = 880, 268
    days = contrib["days"]
    palette = ["#111827", "#1e3a8a", "#3b5bdb", "#818cf8", "#f5c451"]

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


def render_rhythm(telemetry: dict, contrib: dict, static: bool) -> str:
    """24-hour IST Polar Commit Clock + 7-day Weekday Velocity strip."""
    w, h = 880, 248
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

    # Polar clock on the left (center 138, 142)
    pcx, pcy = 138.0, 144.0
    r_inner, r_outer = 24.0, 74.0
    max_h = max(hours) or 1

    for ring_r in (38, 56, 74):
        parts.append(f'<circle cx="{pcx}" cy="{pcy}" r="{ring_r}" fill="none" stroke="#1e293b" stroke-width="0.9" stroke-dasharray="2 4"/>')

    # Sweeping subtle radar hand
    if not static:
        parts.append(
            f'<line x1="{pcx}" y1="{pcy}" x2="{pcx}" y2="{pcy - r_outer}" stroke="{GOLD}" stroke-opacity="0.28" stroke-width="1.3">'
            f'<animateTransform attributeName="transform" type="rotate" from="0 {pcx} {pcy}" to="360 {pcx} {pcy}" dur="24s" repeatCount="indefinite"/>'
            f'</line>'
        )

    for hr in range(24):
        ang = math.radians(hr * 15 - 90)  # 00h at top
        cnt = hours[hr]
        frac = cnt / max_h
        r_tip = r_inner + 4 + frac * (r_outer - r_inner - 4)
        x0 = pcx + r_inner * math.cos(ang)
        y0 = pcy + r_inner * math.sin(ang)
        x1 = pcx + r_tip * math.cos(ang)
        y1 = pcy + r_tip * math.sin(ang)
        is_night = hr >= 21 or hr <= 2
        col = GOLD if hr == peak_hr else (CYAN if is_night else "#6366f1")
        op = 0.28 + 0.72 * frac
        parts.append(
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
            f'stroke="{col}" stroke-width="{3.6 if cnt > 0 else 1.5}" stroke-linecap="round" opacity="{op:.2f}">'
            f'<title>{hr:02d}:00 IST — {cnt} commits</title></line>'
        )

    # Hour compass markers
    for hr, lbl, dx, dy in [(0, "00h", 0, -83), (6, "06h", 86, 4), (12, "12h", 0, 91), (18, "18h", -88, 4)]:
        parts.append(f'<text x="{pcx + dx}" y="{pcy + dy}" fill="{MUTED}" font-family="{MONO}" font-size="9" text-anchor="middle">{lbl}</text>')
    parts.append(f'<circle cx="{pcx}" cy="{pcy}" r="18" fill="#060913" stroke="{FRAME}" stroke-width="1"/>')
    parts.append(f'<text x="{pcx}" y="{pcy + 3.5}" fill="{GOLD}" font-family="{MONO}" font-size="9.5" font-weight="700" text-anchor="middle">{peak_hr:02d}:00</text>')

    # Middle: 7-day Weekday velocity bars
    wx0 = 285
    wy_base = 192
    w_max_h = 98.0
    max_w = max((d["count"] for d in weekdays), default=1) or 1
    parts.append(f'<text x="{wx0}" y="68" fill="{SILVER}" font-family="{MONO}" font-size="10.5">WEEKDAY VELOCITY</text>')
    for idx, wd in enumerate(weekdays):
        bx = wx0 + idx * 46
        cnt = wd["count"]
        bh = max(6.0, (cnt / max_w) * w_max_h)
        by = wy_base - bh
        is_top = wd["day"] == top_day
        bcol = GOLD if is_top else "#4f6df5"
        delay = 0.06 * idx
        parts.append(f'<rect x="{bx}" y="{wy_base - w_max_h}" width="26" height="{w_max_h}" rx="5" fill="#111827"/>')
        parts.append(
            f'<rect class="wbar" x="{bx}" y="{by:.1f}" width="26" height="{bh:.1f}" rx="5" fill="{bcol}" style="animation-delay:{delay:.2f}s"/>'
        )
        parts.append(f'<text x="{bx + 13}" y="{by - 6:.1f}" fill="{SILVER if is_top else MUTED}" font-family="{MONO}" font-size="9" text-anchor="middle">{cnt}</text>')
        parts.append(f'<text x="{bx + 13}" y="{wy_base + 16}" fill="{GOLD if is_top else MUTED}" font-family="{MONO}" font-size="10" text-anchor="middle">{wd["day"]}</text>')

    # Right telemetry summary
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


if __name__ == "__main__":
    main()
