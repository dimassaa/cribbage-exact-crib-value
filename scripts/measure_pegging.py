#!/usr/bin/env python3
"""Measure pegging state counts and timing on a labelled sample."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cribbage.cards import card_id  # noqa: E402
from cribbage.pegging import pegging_state_stats  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261129)
    args = ap.parse_args()

    # The exhaustive maximum is the known worst matchup; state_count is an
    # exhaustive traversal for that matchup, not a sampled maximum.
    a234 = [card_id(r, 0) for r in (1, 2, 3, 4)]
    worst = pegging_state_stats([a234, a234])
    print(f"exhaustive maximum: {worst['states']} states (A-2-3-4 vs A-2-3-4)")

    rng = np.random.default_rng(args.seed)
    states: list[int] = []
    times: list[float] = []
    for _ in range(args.sample):
        deck = rng.permutation(52)
        hands = [deck[0:4], deck[4:8]]
        started = time.perf_counter()
        stats = pegging_state_stats(hands)
        times.append((time.perf_counter() - started) * 1000)
        states.append(stats["states"])
    arr = np.array(states)
    print(f"sample mean states: {arr.mean():.1f} over {args.sample} deals")
    print(f"sample p95 states: {np.quantile(arr, 0.95):.1f}")
    print(f"sample maximum: {arr.max()} states (a 400-deal sample maximum is not a bound)")
    print(f"timing sample maximum: {max(times):.3f} ms (labelled sample maximum, not a gate)")
    print(f"timing median: {np.median(times):.3f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
