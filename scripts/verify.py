#!/usr/bin/env python3
"""Recompute the headline from committed summaries and re-run the prior check."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from cribbage.stats import joint_pair_bootstrap, percentile_interval  # noqa: E402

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

        # The headline interval must be reproduced from committed inputs, not
        # from the gitignored campaign log.  a_plus_b_pairs.csv holds the
        # integer per-pair EG-AG series; the stored seed and resample count give
        # the same joint percentile interval.
        if abs(float(headline["A_plus_B"]) - (cells["EG"] - cells["AG"])) > TOL:
            problems.append(
                f"A+B point {headline['A_plus_B']} != EG-AG {cells['EG'] - cells['AG']}"
            )
        if "A+B" not in decomp:
            problems.append("decomposition.csv has no A+B row")
        elif abs(decomp["A+B"] - float(headline["A_plus_B"])) > TOL:
            problems.append(f"decomposition A+B {decomp['A+B']} != headline")
        pairs_path = summaries / "a_plus_b_pairs.csv"
        if not pairs_path.exists():
            problems.append(f"missing {pairs_path}")
        else:
            values = np.array(
                [float(r["EG_minus_AG"]) for r in _read(pairs_path)], dtype=np.float64
            )
            if len(values) != int(headline["n_pairs"]):
                problems.append(
                    f"a_plus_b_pairs has {len(values)} rows, expected {headline['n_pairs']}"
                )
            expected_lo, expected_hi = percentile_interval(
                joint_pair_bootstrap(
                    {"ab": values},
                    n_boot=int(headline["A_plus_B_n_boot"]),
                    seed=int(headline["A_plus_B_seed"]),
                )["boot"]["ab"]
            )
            if abs(expected_lo - float(headline["A_plus_B_ci_lo"])) > TOL:
                problems.append(f"A+B CI lo {headline['A_plus_B_ci_lo']} != {expected_lo}")
            if abs(expected_hi - float(headline["A_plus_B_ci_hi"])) > TOL:
                problems.append(f"A+B CI hi {headline['A_plus_B_ci_hi']} != {expected_hi}")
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
    print(
        f"T={headline['T']} A={headline['A']} B={headline['B']} C={headline['C']} "
        f"I={headline['I']}"
    )
    if "A_plus_B" in headline:
        print(
            f"A+B={headline['A_plus_B']} "
            f"CI=[{headline['A_plus_B_ci_lo']}, {headline['A_plus_B_ci_hi']}] "
            f"n={headline['n_pairs']} seed={headline['A_plus_B_seed']} "
            f"resamples={headline['A_plus_B_n_boot']}"
        )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", type=Path, default=None)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    return verify(outdir=args.outdir, quick=args.quick)


if __name__ == "__main__":
    raise SystemExit(main())
