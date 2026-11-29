"""Statistical fixtures and the per-resample decomposition identity."""

from __future__ import annotations

import math

import numpy as np

from cribbage.stats import (
    bootstrap_ratio,
    holm_adjusted_interval,
    joint_pair_bootstrap,
    mcnemar_exact,
    normal_interval,
    percentile_interval,
    wilson,
)


def test_wilson_known_values():
    lo, hi = wilson(0, 10)
    assert abs(lo - 0.0) < 1e-12
    assert abs(hi - 0.2775) < 5e-4
    lo, hi = wilson(5, 10)
    assert abs(lo - 0.2366) < 5e-4
    assert abs(hi - 0.7634) < 5e-4
    lo, hi = wilson(10, 10)
    assert abs(lo - 0.7225) < 5e-4
    assert abs(hi - 1.0) < 1e-12


def test_mcnemar_exact_known():
    assert abs(mcnemar_exact(10, 2) - 0.03857) < 5e-5
    assert abs(mcnemar_exact(5, 5) - 1.0) < 1e-12
    assert abs(mcnemar_exact(0, 7) - 0.015625) < 1e-9


def test_holm_monotone():
    x = np.linspace(-1, 1, 100)
    lo2, hi2 = holm_adjusted_interval(x, k=2)
    lo3, hi3 = holm_adjusted_interval(x, k=3)
    assert (hi3 - lo3) >= (hi2 - lo2)


def test_bootstrap_seed_reproducible():
    cells = {"AG": np.arange(50, dtype=float), "EX": np.arange(50, dtype=float) + 1}
    a = joint_pair_bootstrap(cells, n_boot=100, seed=123)
    b = joint_pair_bootstrap(cells, n_boot=100, seed=123)
    for name in cells:
        assert np.array_equal(a["boot"][name], b["boot"][name])


def test_holm_interval_is_wider():
    x = np.linspace(-1, 1, 200)
    raw = normal_interval(x)
    adj = holm_adjusted_interval(x, k=2)
    ratio = (adj[1] - adj[0]) / (raw[1] - raw[0])
    assert abs(ratio - 2.2414027276049473 / 1.959963984540054) < 1e-4


def test_component_identity_holds_in_every_resample():
    rng = np.random.default_rng(31)
    cells = {name: rng.normal(size=150) for name in ("AG", "RG", "RX", "EG", "EX")}
    res = joint_pair_bootstrap(cells, n_boot=1000, seed=20261129)["boot"]
    T = res["EX"] - res["AG"]
    A = res["RG"] - res["AG"]
    B = res["EG"] - res["RG"]
    C = res["EX"] - res["EG"]
    assert np.max(np.abs(A + B + C - T)) < 1e-12


def test_ratio_bootstrap_matches_manual():
    rng = np.random.default_rng(37)
    num = rng.normal(size=500)
    den = rng.normal(size=500)
    got = bootstrap_ratio(num, den)
    with np.errstate(divide="ignore", invalid="ignore"):
        expected = np.where(den != 0, num / den, np.nan)
    assert np.allclose(got, expected, equal_nan=True)
    lo, hi = percentile_interval(got)
    assert math.isfinite(lo) and math.isfinite(hi)
