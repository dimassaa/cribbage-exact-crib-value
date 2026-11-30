"""Crib closed form, Schell data and rank-only model tables."""

from __future__ import annotations

import inspect
import itertools
import json
import math

import numpy as np

from cribbage.cards import rank_of, suit_of
from cribbage.crib import (
    MODEL_TABLE_M,
    PAIRS,
    _expected_crib_score,
    _oracle_crib_batch,
    crib_ev,
    crib_rank_weights,
    model_table,
    rank_table_from_model,
    schell_value,
    star_bonus,
    uniform_model_table,
)
from cribbage.scoring import score5

from conftest import C


def _brute(d, pool):
    total = 0.0
    n = 0
    for u in itertools.combinations(pool, 2):
        rest = [c for c in pool if c not in u]
        for s in rest:
            total += score5(list(d) + list(u), s, is_crib=True)
            n += 1
    return total / n, n


def test_weights_sum_to_one():
    pool = list(range(46))
    w = crib_rank_weights(pool)
    assert len(w) == 455
    assert abs(float(w.sum()) - 1.0) < 1e-12


def test_closed_form_matches_bruteforce():
    rng = np.random.default_rng(7)
    for _ in range(20):
        H = [int(c) for c in rng.choice(52, 6, replace=False)]
        d = H[:2]
        pool = [c for c in range(52) if c not in H]
        value = crib_ev(d, pool, "uniform")
        brute, n = _brute(d, pool)
        assert n == 45_540
        assert abs(value - brute) < 1e-9


def test_nobs_suits_disjoint():
    rng = np.random.default_rng(11)
    H = [int(c) for c in rng.choice(52, 6, replace=False)]
    d = H[:2]
    pool = [c for c in range(52) if c not in H]
    # Brute nobs fraction and the closed-form sum over the four disjoint suits.
    nobs_hits = 0
    n = 0
    for u in itertools.combinations(pool, 2):
        rest = [c for c in pool if c not in u]
        for s in rest:
            n += 1
            st = suit_of(s)
            if any(rank_of(c) == 11 and suit_of(c) == st for c in list(d) + list(u)):
                nobs_hits += 1
    expected = 0.0
    d_set, pool_set = set(d), set(pool)
    for t in range(4):
        jack = 4 * (11 - 1) + t
        n_t = sum(1 for c in pool if suit_of(c) == t)
        if jack in d_set:
            expected += n_t / 46.0
        elif jack in pool_set:
            expected += (2.0 / 46.0) * ((n_t - 1) / 45.0)
    assert abs(nobs_hits / n - expected) < 1e-12


def test_flush_probability():
    rng = np.random.default_rng(13)
    H = [int(c) for c in rng.choice(52, 6, replace=False)]
    d = H[:2]
    if suit_of(d[0]) != suit_of(d[1]):
        # Choose a same-suit discard explicitly for this test.
        by_suit = {}
        for c in H:
            by_suit.setdefault(suit_of(c), []).append(c)
        suit = max(by_suit, key=lambda s: len(by_suit[s]))
        if len(by_suit[suit]) < 2:
            return
        d = by_suit[suit][:2]
    pool = [c for c in range(52) if c not in H]
    flush_hits = 0
    n = 0
    for u in itertools.combinations(pool, 2):
        rest = [c for c in pool if c not in u]
        for s in rest:
            n += 1
            if len({suit_of(c) for c in list(d) + list(u) + [s]}) == 1:
                flush_hits += 1
    t = suit_of(d[0])
    n_t = sum(1 for c in pool if suit_of(c) == t)
    expected = math.comb(n_t, 3) / math.comb(46, 3) if n_t >= 3 else 0.0
    assert abs(flush_hits / n - expected) < 1e-12


def test_oracle_batch_matches_scalar_closed_form():
    """The vectorised oracle must equal the scalar closed form term by term."""
    rng = np.random.default_rng(31)
    for _ in range(12):
        hand = [int(c) for c in rng.choice(52, 6, replace=False)]
        pool = [c for c in range(52) if c not in hand]
        discards = [tuple(hand[i] for i in pair) for pair in itertools.combinations(range(6), 2)]
        candidates = [rng.choice(np.asarray(pool, dtype=np.int8), size=2, replace=False) for _ in range(25)]
        fast = _oracle_crib_batch(discards, pool, candidates)
        for i, d in enumerate(discards):
            slow = min(
                _expected_crib_score(list(d) + list(u), [c for c in pool if c not in u])
                for u in candidates
            )
            assert abs(float(fast[i]) - slow) < 1e-9


def test_schell_tables_symmetric_and_91_values():
    with open("src/cribbage/data/schell_tables.json", encoding="utf-8") as fh:
        data = json.load(fh)
    for key in ("own", "opponent"):
        matrix = data[key]
        for i in range(13):
            for j in range(13):
                assert matrix[i][j] == matrix[j][i]
    assert len(PAIRS) == 91
    assert schell_value([5, 5], True) == 8.79
    assert schell_value([5, 5], False) == 9.37
    assert star_bonus([5, 5]) == 4.0


def test_model_table_default_m_matches_spec():
    # SPEC §3.6 fixes the offline table draw count at 20,000; the defaults on
    # the generator entry points must not silently fall back to a smaller run.
    assert MODEL_TABLE_M == 20_000
    for fn in (uniform_model_table, model_table):
        assert inspect.signature(fn).parameters["m"].default == 20_000


def test_model_table_is_rank_only():
    mu1 = model_table("mu1")
    mu2 = model_table("mu2")
    assert len(mu1) == 91 and len(mu2) == 91
    assert not np.array_equal(mu1, mu2)
    # Deterministic offline generation for a fixed model, M and seed.
    a = rank_table_from_model("uniform", m=50, seed=3)
    b = rank_table_from_model("uniform", m=50, seed=3)
    assert np.array_equal(a, b)
    assert len(a) == 91
