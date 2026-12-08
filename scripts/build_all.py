#!/usr/bin/env python3
"""Rebuild live telemetry and all Solar System SVG assets for mahik504."""
from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run_step(script_name: str) -> None:
    path = os.path.join(HERE, script_name)
    print(f"==> running {script_name}")
    subprocess.run([sys.executable, path], check=True)


def main() -> None:
    run_step("fetch_telemetry.py")
    run_step("prep_photo.py")
    run_step("make_ascii_svg.py")
    run_step("render_solar_svgs.py")
    print("All Solar System profile assets updated.")


if __name__ == "__main__":
    main()
