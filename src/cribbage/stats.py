"""Statistics used by the campaign: paired bootstrap, Wilson, McNemar, Holm."""

from __future__ import annotations

import math
from statistics import NormalDist
from typing import Mapping, Sequence

import numpy as np

Z_95 = 1.959963984540054
Z_9875 = 2.2414027276049473


def normal_interval(
    values: Sequence[float], z: float = Z_95
) -> tuple[float, float]:
    """Normal-theory interval for the mean, printed beside the bootstrap."""
    x = np.asarray(values, dtype=np.float64)
    if len(x) == 0:
        return (math.nan, math.nan)
    mean = float(x.mean())
    se = float(x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else 0.0
    return mean - z * se, mean + z * se


def joint_pair_bootstrap(
    cells: Mapping[str, Sequence[float]],
    n_boot: int = 10000,
    seed: int = 20261129,
) -> dict:
    """Joint paired bootstrap over pair indices.

    One resample of pair ids yields every cell mean, so ``T``, ``A``, ``B``,
    ``C``, ``I`` and ``C/T`` are coherent within each resample rather than
    being ratios of separately bootstrapped means.
    """
    names = list(cells)
    arrays = {name: np.asarray(cells[name], dtype=np.float64) for name in names}
    n = len(next(iter(arrays.values())))
    for name, arr in arrays.items():
        if len(arr) != n:
            raise ValueError(f"cell {name} has {len(arr)} pairs, expected {n}")
    rng = np.random.default_rng(seed)
    boot = {name: np.empty(n_boot, dtype=np.float64) for name in names}
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        for name in names:
            boot[name][b] = arrays[name][idx].mean()
    means = {name: float(arr.mean()) for name, arr in arrays.items()}
    return {"means": means, "boot": boot, "n": n}


def bootstrap_ratio(numerator: Sequence[float], denominator: Sequence[float]) -> np.ndarray:
    """Per-resample ratio; non-finite resamples are dropped downstream."""
    num = np.asarray(numerator, dtype=np.float64)
    den = np.asarray(denominator, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(den != 0, num / den, np.nan)


def percentile_interval(values: Sequence[float], alpha: float = 0.05) -> tuple[float, float]:
    """Percentile bootstrap interval, ignoring non-finite resamples."""
    x = np.asarray(values, dtype=np.float64)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return (math.nan, math.nan)
    return float(np.quantile(x, alpha / 2)), float(np.quantile(x, 1 - alpha / 2))


def wilson(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    """Wilson score interval for a proportion on independent units."""
    if n <= 0:
        raise ValueError("n must be positive")
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value for discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / (2**n)
    return min(1.0, 2 * tail)


def holm_adjusted_interval(
    values: Sequence[float],
    k: int = 2,
    alpha: float = 0.05,
    n_boot: int = 10000,
    seed: int = 20261129,
) -> tuple[float, float]:
    """Normal interval with coverage ``1 - alpha/k`` for a Holm family.

    The spec deliberately uses the conservative fixed coverage rather than the
    step-down procedure, so the printed interval is comparable across tests and
    the MDE arithmetic is transparent.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    z = NormalDist().inv_cdf(1 - alpha / (2 * k))
    return normal_interval(values, z=z)


def effect_dz(values: Sequence[float]) -> float:
    """Paired effect size ``mean / sd``; zero when the difference is constant."""
    x = np.asarray(values, dtype=np.float64)
    sd = float(x.std(ddof=1)) if len(x) > 1 else 0.0
    return float(x.mean() / sd) if sd > 0 else 0.0


def cluster_bootstrap_rate(
    indicators: Sequence[int], n_boot: int = 10000, seed: int = 20261129
) -> tuple[float, float, float]:
    """Win-rate estimate and cluster bootstrap CI over pair indicators."""
    x = np.asarray(indicators, dtype=np.float64)
    rng = np.random.default_rng(seed)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        boot[b] = x[rng.integers(0, len(x), len(x))].mean()
    return float(x.mean()), *percentile_interval(boot)
