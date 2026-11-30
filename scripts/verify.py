#!/usr/bin/env python3
"""Recompute the headline from committed summaries and re-run the prior check."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

# Committed summaries carry six decimals, so a contrast recomputed from two
# rounded cell means can differ from the rounded stored contrast by up to
# 1.5e-6.  The gate must tolerate the storage quantisation, not re-round away a
# real discrepancy: 2e-6 is still two orders below the smallest effect (0.15).
TOL = 2e-6


def _read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _summary_dir(outdir: Path | None) -> Path:
    if outdir is not None:
        return outdir
    full = ROOT / "artifacts"
    manifest = full / "manifest.json"
    if (full / "summaries" / "headline.json").exists() and manifest.exists():
        try:
            if json.loads(manifest.read_text(encoding="utf-8")).get("mode") == "full":
                return full
        except (json.JSONDecodeError, OSError):
            pass
    smoke = ROOT / "artifacts" / "smoke"
    if (smoke / "summaries" / "headline.json").exists():
        return smoke
    return full


def verify(outdir: Path | None = None, quick: bool = False) -> int:
    base = _summary_dir(outdir)
    summaries = base / "summaries"
    headline_path = summaries / "headline.json"
    if not headline_path.exists():
        print(f"FAIL: missing {headline_path}")
        return 1
    headline = json.loads(headline_path.read_text(encoding="utf-8"))
    cells = {r["cell"]: float(r["mean"]) for r in _read(summaries / "cells.csv")}
    decomp = {r["component"]: float(r["estimate"]) for r in _read(summaries / "decomposition.csv")}

    problems: list[str] = []
    if {"AG", "RG", "RX", "EG", "EX"} <= set(cells):
        expected = {
            "T": cells["EX"] - cells["AG"],
            "A": cells["RG"] - cells["AG"],
            "B": cells["EG"] - cells["RG"],
            "C": cells["EX"] - cells["EG"],
            "I": (cells["EX"] - cells["EG"]) - (cells["RX"] - cells["RG"]),
        }
        for name, value in expected.items():
            if abs(decomp[name] - value) > TOL:
                problems.append(f"decomposition {name}: {decomp[name]} != {value}")
            if abs(float(headline[name]) - value) > TOL:
                problems.append(f"headline {name}: {headline[name]} != {value}")
        identity = decomp["A"] + decomp["B"] + decomp["C"]
        if abs(identity - decomp["T"]) > TOL:
            problems.append(f"A+B+C = {identity} != T = {decomp['T']}")
    else:
        print("note: summary set is a reduced subset; skipping decomposition identity")

    # Prior-result check, independent of the game path.
    from verify_prior_result import EXPECTED_VALUE, martin_value, martin_rounding

    limit = 200_000 if quick else None
    value = martin_value(limit=limit)
    if limit is None:
        if value != EXPECTED_VALUE:
            problems.append(f"Martin value {value} != {EXPECTED_VALUE}")
        if martin_rounding(value) != 8.293938:
            problems.append(f"Martin 6dp {martin_rounding(value)} != 8.293938")
        print(f"Martin exact: {value} ({float(value):.12f})")
    else:
        print(f"Martin quick sample: {float(value):.6f} over {limit:,} hands (not the exact gate)")

    # Figure presence is a cheap traceability check.
    figures = sorted((base / "figures").glob("fig*.png"))
    if len(figures) < 7:
        problems.append(f"expected 7 figures, found {len(figures)}")

    if problems:
        for problem in problems:
            print(f"FAIL: {problem}")
        return 1
    print(f"OK: verified {base}")
    print(f"T={headline['T']} A={headline['A']} B={headline['B']} C={headline['C']} I={headline['I']}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", type=Path, default=None)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    return verify(outdir=args.outdir, quick=args.quick)


if __name__ == "__main__":
    raise SystemExit(main())
