"""Determinism across worker counts, seed uniqueness and smoke timing."""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

import numpy as np

from cribbage.experiments import _pair_job, run_campaign, seed_for


def _hash_tree(base: Path) -> dict[str, str]:
    out = {}
    for path in sorted(base.rglob("*")):
        if path.is_file():
            out[str(path.relative_to(base))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def test_worker_count_invariance(tmp_path):
    one = tmp_path / "one"
    four = tmp_path / "four"
    run_campaign("determinism", workers=1, n_pairs=300, outdir=one)
    run_campaign("determinism", workers=4, n_pairs=300, outdir=four)
    h1 = _hash_tree(one / "summaries")
    h4 = _hash_tree(four / "summaries")
    assert h1 == h4
    f1 = _hash_tree(one / "figures")
    f4 = _hash_tree(four / "figures")
    assert f1 == f4


def test_seed_spawn_keys_unique():
    seeds = {seed_for(20261129, exp, pair, cell) for exp in range(5) for pair in range(100) for cell in range(8)}
    assert len(seeds) == 5 * 100 * 8


def test_smoke_under_three_minutes(tmp_path):
    """Run the real 150-pair smoke path, not a shrunken stand-in."""
    started = time.perf_counter()
    run_campaign("smoke", workers=1, outdir=tmp_path / "smoke")
    elapsed = time.perf_counter() - started
    assert elapsed < 180.0


def test_state_summaries_are_deterministic_with_timing_free_columns(tmp_path):
    """state_deals > 0 must still produce byte-identical summaries.

    The old pegging_states.csv carried a wall-clock `ms` column, so this path
    differed on every rerun while the state_deals = 0 determinism test passed.
    """
    one = tmp_path / "one"
    four = tmp_path / "four"
    run_campaign("determinism", workers=1, n_pairs=20, state_deals=6, outdir=one)
    run_campaign("determinism", workers=4, n_pairs=20, state_deals=6, outdir=four)
    h1 = _hash_tree(one / "summaries")
    h4 = _hash_tree(four / "summaries")
    assert "pegging_states.csv" in h1
    assert h1 == h4


def test_reduction_uses_pair_order():
    cells = ("AG", "EG")
    items = [_pair_job((pair, 20261132, cells)) for pair in (2, 0, 1)]
    arr = np.zeros(3)
    for item in items:
        arr[item["pair"]] = item["scores"]["AG"]
    direct = [_pair_job((pair, 20261132, cells))["scores"]["AG"] for pair in range(3)]
    assert list(arr) == direct
