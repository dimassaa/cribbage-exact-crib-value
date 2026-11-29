"""Belief sampler: posterior pool, rejection policy and observed plays."""

from __future__ import annotations

import numpy as np

from cribbage.belief import sample_many, sample_opponent_hand, unseen_deal_pool

from conftest import C


def test_belief_sampler_excludes_played_cards():
    rng = np.random.default_rng(3)
    ours = [C("5C"), C("5D"), C("5H"), C("JS"), C("KC"), C("QD")]
    starter = C("2C")
    pool = unseen_deal_pool(ours, starter)
    assert len(pool) == 45
    assert not set(pool) & set(ours)
    assert starter not in pool
    sample = sample_opponent_hand(
        ours, starter, rng, opponent_is_dealer=False, played=(), max_attempts=500
    )
    assert len(sample) == 4
    assert set(sample) <= set(pool)


def test_sampler_conditions_on_played_cards():
    rng = np.random.default_rng(5)
    ours = [C("5C"), C("5D"), C("5H"), C("JS"), C("KC"), C("QD")]
    starter = C("2C")
    played = (C("3C"),)
    sample = sample_opponent_hand(
        ours, starter, rng, opponent_is_dealer=True, played=played, max_attempts=1000
    )
    assert set(played) <= set(sample)
    assert len(sample) == 4


def test_sample_many_reports_acceptance():
    rng = np.random.default_rng(9)
    ours = [C("5C"), C("5D"), C("5H"), C("JS"), C("KC"), C("QD")]
    samples, rate = sample_many(
        ours, C("2C"), rng, 8, opponent_is_dealer=False, played=()
    )
    assert len(samples) == 8
    assert 0.0 < rate <= 1.0
