"""PIMC replicate reporting, noise rule and posterior hygiene."""

from __future__ import annotations

import csv

import numpy as np

from cribbage.belief import sample_opponent_hand
from cribbage.experiments import pimc_noise_rule

from conftest import C, SMOKE


def test_pimc_replicates_reported():
    with open(SMOKE / "summaries" / "pimc.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 2
    assert {int(r["replicate"]) for r in rows} == {1, 2}
    for row in rows:
        assert float(row["ci_lo"]) <= float(row["gap"]) <= float(row["ci_hi"])
        assert int(row["M"]) > 0
        assert 0.0 < float(row["acceptance_rate"]) <= 1.0


def test_pimc_noise_rule_fires():
    assert pimc_noise_rule(1.0, 2.0, 1.0)
    assert not pimc_noise_rule(1.0, 1.2, 1.0)


def test_belief_sampler_excludes_played_cards():
    rng = np.random.default_rng(41)
    ours = [C("5C"), C("5D"), C("5H"), C("JS"), C("KC"), C("QD")]
    played = (C("3C"),)
    sample = sample_opponent_hand(
        ours, C("2C"), rng, opponent_is_dealer=False, played=played, max_attempts=1000
    )
    assert set(played) <= set(sample)
    assert C("2C") not in sample
    assert not set(sample) & set(ours)
