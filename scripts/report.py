#!/usr/bin/env python3
"""Regenerate figures and HTML from committed summaries."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cribbage.figures import make_all_figures  # noqa: E402
from cribbage.report import write_report  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=None)
    args = ap.parse_args()
    base = args.dir or (ROOT / "artifacts" / "smoke" if (ROOT / "artifacts/smoke/summaries").exists() else ROOT / "artifacts")
    make_all_figures(base / "summaries", base / "figures")
    write_report(base / "summaries", base / "reports", mode="smoke" if "smoke" in str(base) else "full")
    print(f"regenerated {base / 'figures'} and {base / 'reports'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
