#!/usr/bin/env python3
"""Fetch verified GitHub telemetry for mahik504 without requiring a user PAT.

Computes:
  1. data/contributions.json       - 53-week daily heatmap, streaks, best day (no auth needed)
  2. data/profile_telemetry.json   - Verified authored language percentages (excluding vendored
     skills/, node_modules/, lockfiles, and notebook image dumps), flagship project planets
     with real language moons, recent push comets, and 24-hour IST commit cadence.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys
from collections import Counter, defaultdict
import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DATA_DIR = os.path.join(ROOT, "data")
CONTRIB_OUT = os.path.join(DATA_DIR, "contributions.json")
TELEMETRY_OUT = os.path.join(DATA_DIR, "profile_telemetry.json")

USERNAME = os.environ.get("GH_PROFILE_USER", "mahik504")

EXT_LANG = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".jsx": "JavaScript",
    ".go": "Go",
    ".html": "HTML/CSS",
    ".css": "HTML/CSS",
    ".scss": "HTML/CSS",
    ".sh": "Shell",
    ".ps1": "Shell",
    ".sql": "SQL",
}

SKIP_DIRS = (
    "node_modules/",
    "dist/",
    "build/",
    ".next/",
    "vendor/",
    "__pycache__/",
    ".venv/",
    "venv/",
    "skills/",
)
SKIP_FILES = (
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    ".min.js",
    ".min.css",
    ".bundle.js",
)

# Project planets shown in solar-orbits.svg (projects as planets, their real languages as moons)
ORBIT_PLANETS = [
    {
        "repo": "AstroVerse",
        "label": "AstroVerse",
        "color": "#38bdf8",
        "ring": True,
        "radius": 12.5,
        "dur": 22.0,
        "begin": -13.64,
        "moons": ["Python", "TypeScript"],
    },
    {
        "repo": "limitless-claude",
        "label": "limitless-claude",
        "color": "#f5c451",
        "ring": False,
        "radius": 12.2,
        "dur": 32.0,
        "begin": -4.48,
        "moons": ["JavaScript", "Shell"],
    },
    {
        "repo": "orchestra-workflow",
        "label": "orchestra-workflow",
        "color": "#818cf8",
        "ring": True,
        "radius": 11.8,
        "dur": 44.0,
        "begin": -37.84,
        "moons": ["Go", "JavaScript", "TypeScript"],
    },
    {
        "repo": "XplainAI",
        "label": "XplainAI",
        "color": "#34d399",
        "ring": False,
        "radius": 11.5,
        "dur": 58.0,
        "begin": -20.88,
        "moons": ["Python", "TypeScript"],
    },
    {
        "repo": "Code-and-Paint",
        "label": "Code&Paint",
        "color": "#fb7185",
        "ring": False,
        "radius": 11.2,
        "dur": 74.0,
        "begin": -54.76,
        "moons": ["HTML/CSS", "JavaScript"],
    },
    {
        "repo": "lyra",
        "label": "LYRA",
        "color": "#60a5fa",
        "ring": False,
        "radius": 10.8,
        "dur": 92.0,
        "begin": -3.68,
        "moons": ["TypeScript", "HTML/CSS"],
    },
]

FEATURED_CARDS = [
    {
        "repo": "AstroVerse",
        "kind": "evomoe",
        "tagline": "EvoMoE exoplanet transit vetting: CNN shape, Transformer fold, and Star physics fused via softmax.",
        "primary_lang": "Python",
    },
    {
        "repo": "limitless-claude",
        "kind": "omniroute",
        "tagline": "Multi-provider agent gateway on OmniRoute :20128. Six model tiers, 16 providers, sub-2s failover.",
        "primary_lang": "JavaScript",
    },
    {
        "repo": "orchestra-workflow",
        "kind": "controlplane",
        "tagline": "Control plane v5.5.0 compiling one skill contract across Cursor, Claude Code, Antigravity & Codex.",
        "primary_lang": "Go",
    },
    {
        "repo": "XplainAI",
        "kind": "epistemic",
        "tagline": "Evidence-first research OS decomposing claims into bounding-box chunks and 3D knowledge graphs.",
        "primary_lang": "Python",
    },
]


def gh_headers() -> dict[str, str]:
    headers = {
        "User-Agent": f"{USERNAME}-profile-art/2.0",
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

    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0:
        idx -= 1
    cur_len = 0
    cur_end = days[idx]["date"] if idx >= 0 else None
    while idx >= 0 and days[idx]["count"] > 0:
        cur_len += 1
        idx -= 1
    cur_start = days[idx + 1]["date"] if cur_len > 0 else None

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


def analyze_repo_sources_and_cadence(repos: list[dict], headers: dict[str, str]) -> tuple[list[dict], int, dict]:
    """Walk real authored source trees (ignoring vendored dirs/lockfiles/notebook plot dumps)
    and inspect commit timestamps in IST (UTC+5:30)."""
    lang_bytes: dict[str, int] = defaultdict(int)
    lang_files: dict[str, int] = defaultdict(int)
    lang_repos: dict[str, set[str]] = defaultdict(set)

    ist_hours = [0] * 24
    weekday_order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    weekdays = {w: 0 for w in weekday_order}
    commits_sampled = 0

    for r in repos:
        name = r["name"]
        branch = r.get("default_branch") or "main"

        # 1. Inspect real git tree
        tr = requests.get(
            f"https://api.github.com/repos/{USERNAME}/{name}/git/trees/{branch}?recursive=1",
            headers=headers,
            timeout=20,
        )
        if tr.status_code in (403, 429):
            raise RuntimeError(f"GitHub API rate limit hit on {name} tree ({tr.status_code})")
        if tr.status_code == 200:
            for item in tr.json().get("tree", []):
                if item.get("type") != "blob":
                    continue
                pl = item["path"].lower()
                if any(sd in pl for sd in SKIP_DIRS) or any(pl.endswith(sf) for sf in SKIP_FILES):
                    continue
                _, ext = os.path.splitext(pl)
                if ext in EXT_LANG:
                    lang = EXT_LANG[ext]
                    sz = int(item.get("size") or 0)
                    # Cap giant single-file bundled studio HTML files so 2 monolithic canvases don't drown out hundreds of source files
                    eff_sz = min(sz, 60000) if ext == ".html" else sz
                    lang_bytes[lang] += eff_sz
                    lang_files[lang] += 1
                    lang_repos[lang].add(name)
                elif ext == ".ipynb":
                    # Count Python logic in notebooks (~12KB code weight per notebook, excluding embedded PNG outputs)
                    lang_bytes["Python"] += 12000
                    lang_files["Python"] += 1
                    lang_repos["Python"].add(name)

        # 2. Sample commit cadence (IST)
        cr = requests.get(
            f"https://api.github.com/repos/{USERNAME}/{name}/commits?per_page=100",
            headers=headers,
            timeout=20,
        )
        if cr.status_code in (403, 429):
            raise RuntimeError(f"GitHub API rate limit hit on {name} commits ({cr.status_code})")
        if cr.status_code == 200:
            for c in cr.json():
                author_name = (c.get("commit", {}).get("author", {}).get("name") or "").lower()
                msg = (c.get("commit", {}).get("message") or "").lower()
                if "[skip ci]" in msg or "github-actions" in author_name:
                    continue
                dt_str = c.get("commit", {}).get("author", {}).get("date")
                if not dt_str:
                    continue
                dt = datetime.datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
                ist = dt + datetime.timedelta(hours=5, minutes=30)
                ist_hours[ist.hour] += 1
                weekdays[ist.strftime("%a")] += 1
                commits_sampled += 1

    total_bytes = sum(lang_bytes.values()) or 1
    total_files = sum(lang_files.values())
    languages = []
    for lang, b in sorted(lang_bytes.items(), key=lambda x: -x[1]):
        pct = round(b * 100.0 / total_bytes, 1)
        if pct < 0.5:
            continue
        languages.append(
            {
                "name": lang,
                "bytes": b,
                "files": lang_files[lang],
                "repo_count": len(lang_repos[lang]),
                "percent": pct,
                "percent_int": max(1, round(pct)),
            }
        )

    # Peak window detection
    peak_hour = max(range(24), key=lambda h: ist_hours[h]) if commits_sampled else 0
    night_commits = sum(ist_hours[h] for h in [21, 22, 23, 0, 1, 2, 3])
    day_commits = sum(ist_hours[h] for h in range(9, 18))
    top_day = max(weekday_order, key=lambda w: weekdays[w]) if commits_sampled else "Tue"

    cadence = {
        "commits_sampled": commits_sampled,
        "ist_hours": ist_hours,
        "weekdays": [{"day": w, "count": weekdays[w]} for w in weekday_order],
        "peak_hour_ist": peak_hour,
        "night_commits": night_commits,
        "day_commits": day_commits,
        "top_day": top_day,
    }
    return languages[:6], total_files, cadence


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

    repo_map = {r["name"]: r for r in repos}
    total_stars = sum(int(r.get("stargazers_count") or 0) for r in repos)

    languages, total_files, cadence = analyze_repo_sources_and_cadence(repos, headers)

    # Fallback if API tree calls were throttled locally without token
    if not languages and os.path.exists(TELEMETRY_OUT):
        cached = json.load(open(TELEMETRY_OUT, encoding="utf-8"))
        languages = cached.get("languages", [])
        total_files = cached.get("total_authored_files", 0)
        if not cadence.get("commits_sampled"):
            cadence = cached.get("cadence", cadence)

    moons = []
    for idx, spec in enumerate(FEATURED_CARDS):
        r = repo_map.get(spec["repo"], {})
        moons.append(
            {
                "index": idx + 1,
                "name": spec["repo"],
                "url": r.get("html_url") or f"https://github.com/{USERNAME}/{spec['repo']}",
                "description": spec["tagline"],
                "stars": int(r.get("stargazers_count") or 0),
                "forks": int(r.get("forks_count") or 0),
                "language": spec["primary_lang"],
                "kind": spec["kind"],
                "pushed_at": (r.get("pushed_at") or "")[:10],
            }
        )

    orbit_planets = []
    for idx, p in enumerate(ORBIT_PLANETS):
        r = repo_map.get(p["repo"], {})
        orbit_planets.append(
            {
                "index": idx,
                "repo": p["repo"],
                "label": p["label"],
                "color": p["color"],
                "ring": p["ring"],
                "radius": p["radius"],
                "dur": p["dur"],
                "begin": p["begin"],
                "moons": p["moons"],
                "stars": int(r.get("stargazers_count") or 0),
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
        if len(comets) >= 3:
            break

    return {
        "username": user.get("login", USERNAME),
        "name": user.get("name") or "Mahaveer Singh Gehlot",
        "followers": int(user.get("followers") or 0),
        "following": int(user.get("following") or 0),
        "public_repos": int(user.get("public_repos") or len(repos)),
        "total_stars": total_stars,
        "total_authored_files": total_files,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "languages": languages,
        "orbit_planets": orbit_planets,
        "moons": moons,
        "comets": comets,
        "cadence": cadence,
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
        langs_str = ", ".join(f"{l['name']} {l['percent_int']}% ({l['files']}f)" for l in telemetry["languages"])
        print(
            f"wrote {TELEMETRY_OUT}: {telemetry['public_repos']} public repos, "
            f"{telemetry['total_authored_files']} source files | {langs_str}"
        )
        print(
            f"cadence: {telemetry['cadence']['commits_sampled']} commits sampled, "
            f"peak {telemetry['cadence']['peak_hour_ist']:02d}:00 IST, top day {telemetry['cadence']['top_day']}"
        )
    except Exception as exc:
        if os.path.exists(TELEMETRY_OUT):
            print(f"warning: REST fetch failed ({exc}); keeping cached {TELEMETRY_OUT}", file=sys.stderr)
        else:
            raise


if __name__ == "__main__":
    main()
