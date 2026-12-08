#!/usr/bin/env python3
"""Fetch live public GitHub telemetry for mahik504 without requiring a user PAT.

Outputs:
  - data/contributions.json       (53-week daily calendar, streaks, best day)
  - data/profile_telemetry.json   (language distribution, Moon repos, recent push comets)

Uses GitHub's public contributions HTML endpoint and public REST API (honoring
GITHUB_TOKEN when run inside GitHub Actions for higher rate limits).
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys
import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DATA_DIR = os.path.join(ROOT, "data")
CONTRIB_OUT = os.path.join(DATA_DIR, "contributions.json")
TELEMETRY_OUT = os.path.join(DATA_DIR, "profile_telemetry.json")

USERNAME = os.environ.get("GH_PROFILE_USER", "mahik504")
FEATURED_MOONS = [
    {
        "repo": "AstroVerse",
        "kind": "transit",
        "tagline": "Explainable MoE (EvoMoE) for TESS exoplanet transit vetting with FastAPI and AstroLens.",
    },
    {
        "repo": "limitless-claude",
        "kind": "router",
        "tagline": "Multi-provider agent runtime v8.5.0. Sub-2s routing across 16 providers; 97/97 tests pass.",
    },
    {
        "repo": "orchestra-workflow",
        "kind": "control",
        "tagline": "Control plane v5.5.0 for Cursor, Claude Code, Antigravity, and Codex with hash-synced skills.",
    },
    {
        "repo": "XplainAI",
        "kind": "graph",
        "tagline": "Explainable research workspace from IIIT Pune finals. Claims, evidence chunks, 2D/3D graph.",
    },
]


def gh_headers() -> dict[str, str]:
    headers = {
        "User-Agent": f"{USERNAME}-profile-art/1.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_contributions() -> dict:
    url = f"https://github.com/users/{USERNAME}/contributions"
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    cells = soup.select("td.ContributionCalendar-day")
    if not cells:
        raise RuntimeError("No calendar cells found in GitHub contributions response")

    days = []
    for td in cells:
        date = td.get("data-date")
        if not date:
            continue
        td_id = td.get("id")
        tooltip_el = soup.find("tool-tip", attrs={"for": td_id}) if td_id else None
        text = tooltip_el.get_text(strip=True) if tooltip_el else ""
        if re.search(r"no contributions", text, re.I):
            count = 0
        else:
            m = re.match(r"(\d+)", text)
            count = int(m.group(1)) if m else 0
        level = int(td.get("data-level") or 0)
        days.append({"date": date, "count": count, "level": level})

    days.sort(key=lambda d: d["date"])

    # Current streak
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0:
        idx -= 1
    cur_len = 0
    cur_end = days[idx]["date"] if idx >= 0 else None
    while idx >= 0 and days[idx]["count"] > 0:
        cur_len += 1
        idx -= 1
    cur_start = days[idx + 1]["date"] if cur_len > 0 else None

    # Longest streak
    long_len = run = 0
    long_start = long_end = None
    run_start_idx = 0
    for i, d in enumerate(days):
        if d["count"] > 0:
            if run == 0:
                run_start_idx = i
            run += 1
            if run > long_len:
                long_len = run
                long_start = days[run_start_idx]["date"]
                long_end = d["date"]
        else:
            run = 0

    total = sum(d["count"] for d in days)
    active_days = sum(1 for d in days if d["count"] > 0)
    best = max(days, key=lambda d: d["count"]) if days else {"date": "", "count": 0}

    monthly: dict[str, int] = {}
    for d in days:
        key = d["date"][:7]
        monthly[key] = monthly.get(key, 0) + d["count"]

    return {
        "username": USERNAME,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "range": {"start": days[0]["date"], "end": days[-1]["date"]},
        "total_contributions": total,
        "active_days": active_days,
        "avg_per_active_day": round(total / active_days, 1) if active_days else 0,
        "current_streak": {"length": cur_len, "start": cur_start, "end": cur_end},
        "longest_streak": {"length": long_len, "start": long_start, "end": long_end},
        "best_day": {"date": best["date"], "count": best["count"]},
        "monthly": [{"month": k, "total": v} for k, v in sorted(monthly.items())],
        "days": days,
    }


def fetch_profile_telemetry() -> dict:
    headers = gh_headers()
    user_resp = requests.get(f"https://api.github.com/users/{USERNAME}", headers=headers, timeout=20)
    user_resp.raise_for_status()
    user = user_resp.json()

    repos_resp = requests.get(
        f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=pushed",
        headers=headers,
        timeout=20,
    )
    repos_resp.raise_for_status()
    repos = [r for r in repos_resp.json() if not r.get("fork")]

    lang_bytes: dict[str, int] = {}
    lang_repos: dict[str, int] = {}
    repo_map: dict[str, dict] = {}
    total_stars = 0

    for r in repos:
        name = r["name"]
        repo_map[name] = r
        total_stars += int(r.get("stargazers_count") or 0)
        l_resp = requests.get(r["languages_url"], headers=headers, timeout=20)
        if l_resp.status_code == 200:
            langs = l_resp.json()
            for lang, b in langs.items():
                lang_bytes[lang] = lang_bytes.get(lang, 0) + int(b)
            if r.get("language"):
                p_lang = r["language"]
                lang_repos[p_lang] = lang_repos.get(p_lang, 0) + 1
            elif langs:
                top_l = max(langs.items(), key=lambda x: x[1])[0]
                lang_repos[top_l] = lang_repos.get(top_l, 0) + 1

    total_bytes = sum(lang_bytes.values()) or 1
    top_languages = []
    for lang, b in sorted(lang_bytes.items(), key=lambda x: -x[1])[:6]:
        pct = round(b * 100.0 / total_bytes, 1)
        top_languages.append(
            {
                "name": lang,
                "bytes": b,
                "percent": pct,
                "percent_int": max(1, round(pct)),
                "repo_count": lang_repos.get(lang, 1),
            }
        )

    moons = []
    for idx, spec in enumerate(FEATURED_MOONS):
        r = repo_map.get(spec["repo"], {})
        moons.append(
            {
                "index": idx + 1,
                "name": spec["repo"],
                "url": r.get("html_url") or f"https://github.com/{USERNAME}/{spec['repo']}",
                "description": spec["tagline"],
                "stars": int(r.get("stargazers_count") or 0),
                "forks": int(r.get("forks_count") or 0),
                "language": r.get("language") or "Python",
                "kind": spec["kind"],
                "pushed_at": (r.get("pushed_at") or "")[:10],
            }
        )

    comets = []
    for r in repos:
        if r["name"].lower() == USERNAME.lower():
            continue
        comets.append(
            {
                "repo": r["name"],
                "language": r.get("language") or "Code",
                "pushed_at": (r.get("pushed_at") or "")[:10],
            }
        )
        if len(comets) >= 2:
            break

    return {
        "username": user.get("login", USERNAME),
        "name": user.get("name") or "Mahaveer Singh Gehlot",
        "followers": int(user.get("followers") or 0),
        "following": int(user.get("following") or 0),
        "public_repos": int(user.get("public_repos") or len(repos)),
        "total_stars": total_stars,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "languages": top_languages,
        "moons": moons,
        "comets": comets,
    }


def main() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    contrib = fetch_contributions()
    with open(CONTRIB_OUT, "w", encoding="utf-8") as f:
        json.dump(contrib, f, indent=2)
    print(
        f"wrote {CONTRIB_OUT}: {contrib['total_contributions']} contributions, "
        f"current streak {contrib['current_streak']['length']}d, "
        f"longest {contrib['longest_streak']['length']}d"
    )

    try:
        telemetry = fetch_profile_telemetry()
        with open(TELEMETRY_OUT, "w", encoding="utf-8") as f:
            json.dump(telemetry, f, indent=2)
        langs_str = ", ".join(f"{l['name']} {l['percent_int']}%" for l in telemetry["languages"])
        print(f"wrote {TELEMETRY_OUT}: {telemetry['public_repos']} repos | {langs_str}")
    except Exception as exc:
        if os.path.exists(TELEMETRY_OUT):
            print(f"warning: REST fetch failed ({exc}); keeping cached {TELEMETRY_OUT}", file=sys.stderr)
        else:
            raise


if __name__ == "__main__":
    main()
