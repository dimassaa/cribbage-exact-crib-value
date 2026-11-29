"""The 270,725-entry four-card keep table and the conditioning lemma.

``T(K)`` is the sum of ``score5(K, s)`` over every starter ``s`` outside ``K``.
Building it by scoring each of the 12,994,800 (keep, starter) pairs would be
correct but needlessly expensive.  Instead the rank part is aggregated once
per four-rank multiset and the suit corrections are closed forms.
"""

from __future__ import annotations

import hashlib
import itertools
import time
from fractions import Fraction
from functools import lru_cache
from typing import Sequence

import numpy as np

from .cards import RANK, SUIT, rank_of, suit_of
from .scoring import (
    FIVE_INDEX_BY_FOUR_RANK,
    FOUR_RANK_COUNTS,
    RANK_INDEX_4,
    RANK_TABLE,
    score5,
)

N_KEEPS = 270725  # C(52,4)
N_SCORED_PAIRS = 12994800  # C(52,4) * 48

# Instrumentation for the table-build gate.  The acceptance test asserts both
# the wall-clock gate and that the build uses rank lookups, not 13M scorings.
LAST_BUILD_STATS: dict[str, float] = {}


def colex_index(cards4: Sequence[int]) -> int:
    """Colex rank of four distinct 0-based card ids.

    ``rank = C(c1,1) + C(c2,2) + C(c3,3) + C(c4,4)`` for sorted ids.  This is a
    bijection onto ``range(C(52,4))`` and is the canonical keep ordering.
    """
    c = sorted(cards4)
    if len(c) != 4 or len(set(c)) != 4:
        raise ValueError("colex_index needs four distinct cards")
    return sum(_comb(c[i], i + 1) for i in range(4))


@lru_cache(maxsize=None)
def _comb(n: int, k: int) -> int:
    from math import comb

    return comb(n, k)


def _base_rank_sums() -> np.ndarray:
    """Rank part of T aggregated by four-rank multiset."""
    out = np.zeros(len(FOUR_RANK_COUNTS), dtype=np.int32)
    for m4 in range(len(FOUR_RANK_COUNTS)):
        total = 0
        for r in range(1, 14):
            n_r = int(FOUR_RANK_COUNTS[m4, r])
            if n_r == 4:
                continue
            idx = int(FIVE_INDEX_BY_FOUR_RANK[m4, r])
            total += (4 - n_r) * int(RANK_TABLE[idx])
        out[m4] = total
    return out


@lru_cache(maxsize=1)
def build_keep_table() -> np.ndarray:
    """Return the int16 keep table ``T`` of length 270,725."""
    started = time.perf_counter()
    base = _base_rank_sums()
    rank_lookups = len(FOUR_RANK_COUNTS) * 13  # aggregation is the only rank read

    keeps = np.array(list(itertools.combinations(range(52), 4)), dtype=np.int8)
    ranks = RANK[keeps]
    suits = SUIT[keeps]

    sorted_ranks = np.sort(ranks, axis=1)
    m4_ids = np.fromiter(
        (RANK_INDEX_4[tuple(row)] for row in sorted_ranks),
        dtype=np.int32,
        count=keeps.shape[0],
    )
    table = base[m4_ids].astype(np.int32)

    # Flush: a monochrome keep scores four for the held flush against every
    # starter, plus one when the starter also shares the suit (nine such
    # starters).  A non-monochrome keep gains nothing.
    monochrome = (suits == suits[:, [0]]).all(axis=1)
    table += np.where(monochrome, 4 * 48 + 9, 0)

    # Nobs: every starter of suit t scores one when the keep holds J_t; the
    # number of available starters is 13 minus the keep's cards of that suit.
    for suit in range(4):
        has_jack = ((ranks == 11) & (suits == suit)).any(axis=1)
        suited_in_keep = (suits == suit).sum(axis=1)
        table += np.where(has_jack, 13 - suited_in_keep, 0)

    result = np.empty(N_KEEPS, dtype=np.int16)
    colex = np.fromiter(
        (colex_index(tuple(int(c) for c in row)) for row in keeps), dtype=np.int32, count=N_KEEPS
    )
    result[colex] = table.astype(np.int16)
    LAST_BUILD_STATS.clear()
    LAST_BUILD_STATS.update(
        {
            "seconds": time.perf_counter() - started,
            "rank_lookups": rank_lookups,
            "scorings": 0,
        }
    )
    return result


@lru_cache(maxsize=1)
def keep_table() -> np.ndarray:
    """Cached table used by the discard policies."""
    return build_keep_table()


def hand_ev_from_table(
    table: np.ndarray, keep: Sequence[int], d1: int, d2: int
) -> Fraction:
    """Exact 46-starter hand expectation using the conditioning lemma.

    ``U(H,K) = (T(K) - score5(K, d1) - score5(K, d2)) / 46`` as a Fraction, so
    equality tests are exact rather than tolerance-based.
    """
    idx = colex_index(keep)
    numerator = int(table[idx]) - score5(keep, d1) - score5(keep, d2)
    return Fraction(numerator, 46)


def table_digest(table: np.ndarray) -> str:
    """SHA-256 of the little-endian int16 table bytes."""
    return hashlib.sha256(np.ascontiguousarray(table, dtype="<i2").tobytes()).hexdigest()
