"""Discard levels, tie-break, sign convention and the addition tautology."""

from __future__ import annotations

import itertools

import numpy as np

from cribbage.cards import rank_of
from cribbage.discard import choose_discard, discard_objective

from conftest import C


def _all_discards(hand):
    for keep in itertools.combinations(sorted(hand), 4):
        yield tuple(c for c in hand if c not in keep)


def test_perfect_maximises_its_own_objective():
    rng = np.random.default_rng(23)
    for _ in range(2000):
        hand = sorted(int(c) for c in rng.choice(52, 6, replace=False))
        is_dealer = bool(rng.integers(0, 2))
        pair, keep, value = choose_discard(hand, is_dealer, "exact", "uniform")
        for discard in _all_discards(hand):
            alt = discard_objective(hand, discard, is_dealer, "exact", "uniform")
            assert value + 1e-12 >= alt


def test_tie_break_is_lexicographic_smallest():
    hand = [C("5C"), C("5D"), C("5H"), C("5S"), C("6C"), C("7C")]
    pair, keep, value = choose_discard(hand, True, "hand", "uniform")
    best = value
    tied = []
    for discard in _all_discards(hand):
        v = discard_objective(hand, discard, True, "hand", "uniform")
        if abs(v - best) < 1e-12:
            tied.append(tuple(sorted(c for c in hand if c not in discard)))
    assert tuple(keep) == min(tied)


def test_dealer_sign_convention():
    hand = [C("5C"), C("5D"), C("2C"), C("3D"), C("4H"), C("6S")]
    discard = (C("5C"), C("5D"))
    dealer = discard_objective(hand, discard, True, "add", "uniform")
    pone = discard_objective(hand, discard, False, "add", "uniform")
    # Same U, but +8.79 own-crib versus -9.37 opponent-crib.
    assert abs((dealer - pone) - (8.79 + 9.37)) < 1e-12


def test_add_equals_exact_with_schell_table():
    rng = np.random.default_rng(29)
    for _ in range(200):
        hand = sorted(int(c) for c in rng.choice(52, 6, replace=False))
        is_dealer = bool(rng.integers(0, 2))
        add_pair, add_keep, _ = choose_discard(hand, is_dealer, "add", "uniform")
        exact_pair, exact_keep, _ = choose_discard(hand, is_dealer, "exact", "schell")
        assert add_pair == exact_pair
        assert add_keep == exact_keep
