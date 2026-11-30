"""Pegging fixtures, legality, the sign convention and the state-count bound."""

from __future__ import annotations

import numpy as np

from cribbage.cards import card_id, rank_of
from cribbage.pegging import (
    legal_ranks,
    play,
    score_play,
    solve,
    state_count,
)

from conftest import C


def _points_for_sequence(ranks):
    hist: tuple[int, ...] = ()
    count = 0
    out = []
    for r in ranks:
        count += min(r, 10)
        out.append(score_play(hist, r, count))
        hist = (hist + (r,))[-7:]
        if count == 31:
            hist, count = (), 0
    return out


def test_pagat_example_one():
    # A = 10,10,9,6; B = 7,6,5,4.  A leads.
    hand_a = [C("9S"), C("6H"), C("10D"), C("10C")]
    hand_b = [C("6S"), C("5H"), C("4D"), C("7C")]
    queues = {0: [9, 6, 10, 10], 1: [6, 5, 4, 7]}

    def scripted(player, hand, count, hist):
        r = queues[player].pop(0)
        for c in hand:
            if rank_of(c) == r:
                return c
        raise AssertionError("scripted rank not in hand")

    a, b, _trace = play([hand_a, hand_b], leader=0, rule=scripted)
    assert (a, b) == (3, 6)


def test_run_423():
    assert _points_for_sequence([4, 2, 3]) == [0, 0, 3]


def test_run_42343():
    assert _points_for_sequence([4, 2, 3, 4, 3]) == [0, 0, 3, 3, 0]


def test_run_42653():
    assert _points_for_sequence([4, 2, 6, 5, 3]) == [0, 0, 0, 0, 5]


def test_pairs_2_6_12():
    assert _points_for_sequence([4, 4, 4, 4]) == [0, 2, 6, 12]


def test_31_no_last_card():
    # SPEC §9.2 P7 says [0,0,0,2] and "no run"; the 6-7-8 suffix is a run, so
    # the rules-correct array is [0,0,3,2].  The 31 award is still exactly 2.
    assert _points_for_sequence([6, 7, 8, 10]) == [0, 0, 3, 2]


def test_go_point_to_last_player():
    # Pagat example 2: B scores one for last after neither can play.
    hand_a = [C("10S"), C("8H"), C("7D"), C("5C")]
    hand_b = [C("7S"), C("6H"), C("5D"), C("4C")]
    queues = {0: [8, 7, 5, 10], 1: [7, 6, 4, 5]}

    def scripted(player, hand, count, hist):
        r = queues[player].pop(0)
        for c in hand:
            if rank_of(c) == r:
                return c
        raise AssertionError("scripted rank not in hand")

    a, b, _trace = play([hand_a, hand_b], leader=0, rule=scripted)
    assert b >= 1


def test_must_play_if_legal():
    hand_a = [C("5S"), C("5H"), C("5D"), C("5C")]
    hand_b = [C("10S"), C("10H"), C("10D"), C("10C")]
    a, _b, trace = play([hand_a, hand_b], leader=0, rule="greedy")
    assert a >= 0
    # Reconstruct the remaining hands.  A go event is legal only when neither
    # player holds a card that keeps the count at or below 31; a voluntary pass
    # would appear here while a legal card remained.
    remaining = [list(hand_a), list(hand_b)]
    for entry in trace:
        if "event" in entry:
            assert entry["event"] in ("go", "last")
            if entry["event"] == "go":
                for hand in remaining:
                    assert legal_ranks([rank_of(c) for c in hand], entry["count"]) == []
            continue
        assert entry["card"] is not None
        assert entry["count"] <= 31
        assert entry["card"] in remaining[entry["player"]]
        remaining[entry["player"]].remove(entry["card"])
    assert not remaining[0] and not remaining[1]


def test_empty_after_31():
    hand_a = [C("10S"), C("10H"), C("10D"), C("AC")]
    hand_b = [C("10C"), C("9S"), C("9H"), C("AD")]
    # A10, B9, A10, B1, A1 = 31.  B leads the fresh phase with a 10.
    queues = {0: [10, 10, 1, 10], 1: [9, 1, 10, 9]}

    def scripted(player, hand, count, hist):
        r = queues[player].pop(0)
        for c in hand:
            if rank_of(c) == r:
                return c
        raise AssertionError("scripted rank not in hand")

    _a, _b, trace = play([hand_a, hand_b], leader=0, rule=scripted)
    counts = [e["count"] for e in trace if "event" not in e]
    assert 31 in counts
    idx = counts.index(31)
    assert counts[idx + 1] == 10


def test_go_sign_convention():
    hand_a = [C("5S"), C("5H")]
    hand_b = [C("KS"), C("QD")]
    a, b, _trace = play([hand_a, hand_b], leader=0, rule="greedy")
    assert (a, b) == (0, 3)
    ranks_a = tuple(sorted(rank_of(c) for c in hand_a))
    ranks_b = tuple(sorted(rank_of(c) for c in hand_b))
    assert solve(ranks_a, ranks_b, 0, (), None, 0, {}) == -3
    # From B's perspective A is the opponent and A leads: turn=1.
    assert solve(ranks_b, ranks_a, 0, (), None, 1, {}) == 3


def test_value_equals_realised_points():
    rng = np.random.default_rng(17)
    for _ in range(300):
        deck = rng.permutation(52)
        hands = [deck[0:4], deck[4:8]]
        a, b, _trace = play(hands, leader=0, rule=("exact", "greedy"))
        ranks = [tuple(sorted(rank_of(c) for c in hand)) for hand in hands]
        value = solve(ranks[0], ranks[1], 0, (), None, 0, {})
        assert value == a - b


def test_fixtures_are_legal():
    fixtures = [
        [4, 2, 3],
        [4, 2, 3, 4, 3],
        [4, 2, 6, 5, 3],
        [4, 4, 4, 4],
        [6, 9],
        [6, 7, 8, 10],
    ]
    for ranks in fixtures:
        count = 0
        for r in ranks:
            count += min(r, 10)
            assert count <= 31
            if count == 31:
                count = 0
    # P8's line is legal at every play.
    count = 0
    for r in [5, 13, 5, 12]:
        count += min(r, 10)
        assert count <= 31


def test_state_count_max_is_2229():
    hand = [card_id(r, 0) for r in (1, 2, 3, 4)]
    assert state_count([hand, hand]) == 2229
    assert len(legal_ranks((1, 2, 3, 4), 0)) == 4
