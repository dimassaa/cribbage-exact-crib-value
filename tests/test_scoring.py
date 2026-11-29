"""Hand-derived scoring fixtures from SPEC §9.1 plus the published histogram."""

from __future__ import annotations

import numpy as np

from cribbage.scoring import PUBLISHED_HISTOGRAM, full_histogram, score5

from conftest import C


def test_29_hand():
    assert score5([C("5C"), C("5D"), C("5H"), C("JS")], C("5S"), False) == 29


def test_double_double_run():
    assert score5([C("4H"), C("4S"), C("5D"), C("6C")], C("6H"), False) == 24


def test_triple_run():
    assert score5([C("9S"), C("8H"), C("8D"), C("8C")], C("10S"), False) == 15


def test_run_with_nobs():
    assert score5([C("7S"), C("8S"), C("8H"), C("JS")], C("9S"), False) == 13


def test_five_card_flush_hand():
    assert score5([C("2S"), C("3S"), C("4S"), C("5S")], C("6S"), False) == 14


def test_crib_four_card_flush_zero():
    # Four held spades and a non-spade starter: a hand flush would score 4,
    # but a crib flush needs all five.
    assert score5([C("2S"), C("3S"), C("4S"), C("5S")], C("9H"), True) == 6


def test_crib_five_card_flush():
    assert score5([C("2S"), C("3S"), C("4S"), C("5S")], C("9S"), True) == 11


def test_four_kings():
    assert score5([C("KS"), C("KH"), C("KD"), C("KC")], C("5S"), False) == 20


def test_zero_hand():
    assert score5([C("2S"), C("4H"), C("6D"), C("8C")], C("KS"), False) == 0


def test_nobs_in_crib():
    assert score5([C("JS"), C("2H"), C("4D"), C("8C")], C("KS"), True) == 1


def test_f10_four_card_run():
    assert score5([C("6S"), C("6H"), C("7D"), C("8C")], C("9S"), False) == 16


def test_f13_run_and_pair():
    assert score5([C("4S"), C("4H"), C("5D"), C("6C")], C("7S"), False) == 16


def test_f14_flush_and_run():
    assert score5([C("3S"), C("4S"), C("5S"), C("6S")], C("7S"), False) == 14


def test_full_histogram_matches_published():
    got = full_histogram()
    assert got.sum() == 12_994_800
    assert np.array_equal(got, PUBLISHED_HISTOGRAM)
    assert int(got[29]) == 4
    assert int(got[28]) == 76
    assert int(got[0]) == 1_009_008
