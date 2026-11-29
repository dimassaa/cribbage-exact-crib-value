"""Keep-table construction, colex ranking and the conditioning lemma."""

from __future__ import annotations

import itertools
import time
from fractions import Fraction

import numpy as np

from cribbage.keep_table import (
    LAST_BUILD_STATS,
    build_keep_table,
    colex_index,
    hand_ev_from_table,
)
from cribbage.scoring import score5

from conftest import C


def test_table_sum():
    T = build_keep_table()
    assert int(T.sum()) == 61_974_180


def test_table_mean_is_60759_12740():
    T = build_keep_table()
    mean = Fraction(int(T.sum()), 12_994_800)
    assert mean == Fraction(60759, 12740)
    assert abs(float(mean) - 4.7691522762951) < 1e-12


def test_colex_is_bijective():
    indices = {colex_index(c) for c in itertools.combinations(range(52), 4)}
    assert len(indices) == 270_725
    assert min(indices) == 0
    assert max(indices) == 270_724


def test_conditioning_matches_direct_enumeration():
    T = build_keep_table()
    rng = np.random.default_rng(20261129)
    for _ in range(200):
        H = [int(c) for c in rng.choice(52, 6, replace=False)]
        keep = tuple(sorted(int(c) for c in rng.choice(H, 4, replace=False)))
        discard = [c for c in H if c not in keep]
        direct = Fraction(sum(score5(keep, s) for s in range(52) if s not in H), 46)
        assert hand_ev_from_table(T, keep, discard[0], discard[1]) == direct


def test_table_build_under_gate():
    build_keep_table.cache_clear()
    started = time.perf_counter()
    T = build_keep_table()
    elapsed = time.perf_counter() - started
    assert elapsed <= 10.0
    assert T.shape == (270_725,)
    assert T.dtype == np.int16
    # The aggregation uses 13 lookups per four-rank multiset, not 13M scorings.
    assert LAST_BUILD_STATS["rank_lookups"] <= 4_000_000
    assert LAST_BUILD_STATS["scorings"] == 0
