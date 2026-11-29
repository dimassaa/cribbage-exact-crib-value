"""Exact five-card cribbage hand and crib scoring.

The expensive part of cribbage enumeration is not suit handling: the score of
a five-card hand is a function of its rank multiset plus two O(1) suit
corrections (flush and nobs).  ``RANK_TABLE`` stores the 6,188 rank-multiset
scores and every other routine composes those with the corrections.  That is
what makes the 270,725-entry keep table buildable from 13 rank lookups per
keep instead of 48 five-card scorings.
"""

from __future__ import annotations

import itertools
from functools import lru_cache
from typing import Iterable, Sequence

import numpy as np

from .cards import RANK, SUIT, VAL, rank_of, suit_of

# All five-card rank multisets, sorted non-decreasing.  C(13+5-1,5) = 6,188.
RANK_MULTISETS_5: tuple[tuple[int, ...], ...] = tuple(
    itertools.combinations_with_replacement(range(1, 14), 5)
)
RANK_INDEX_5 = {m: i for i, m in enumerate(RANK_MULTISETS_5)}

# All four-card rank multisets, used by the keep-table aggregation.
RANK_MULTISETS_4: tuple[tuple[int, ...], ...] = tuple(
    itertools.combinations_with_replacement(range(1, 14), 4)
)
RANK_INDEX_4 = {m: i for i, m in enumerate(RANK_MULTISETS_4)}

# For each four-rank multiset and each added rank, the index of the five-rank
# multiset.  -1 marks the unreachable five-of-a-kind rows.
FIVE_INDEX_BY_FOUR_RANK = np.full((len(RANK_MULTISETS_4), 14), -1, dtype=np.int16)
for _i, _m4 in enumerate(RANK_MULTISETS_4):
    for _r in range(1, 14):
        FIVE_INDEX_BY_FOUR_RANK[_i, _r] = RANK_INDEX_5[tuple(sorted(_m4 + (_r,)))]

# Number of cards of each rank in a four-rank multiset.
FOUR_RANK_COUNTS = np.zeros((len(RANK_MULTISETS_4), 14), dtype=np.int8)
for _i, _m4 in enumerate(RANK_MULTISETS_4):
    for _r in _m4:
        FOUR_RANK_COUNTS[_i, _r] += 1


def _rank_score_from_counts(counts: Sequence[int]) -> int:
    """Score a five-card rank multiset (fifteen, pairs, longest run)."""
    if max(counts) >= 5:
        # Unreachable in a real deck; stored as -1 so an accidental read fails.
        return -1

    ranks = [r for r in range(1, 14) for _ in range(counts[r])]
    values = [min(r, 10) for r in ranks]
    score = 0

    for k in range(2, 6):
        for subset in itertools.combinations(values, k):
            if sum(subset) == 15:
                score += 2

    for n in counts:
        if n >= 2:
            score += n * (n - 1)  # 2 * C(n,2)

    distinct = [r for r in range(1, 14) if counts[r]]
    best_len = 0
    best_ways = 0
    for start in distinct:
        length = 1
        while start + length <= 13 and counts[start + length]:
            length += 1
        if length >= 3:
            ways = 1
            for r in range(start, start + length):
                ways *= counts[r]
            if length > best_len:
                best_len, best_ways = length, ways
            elif length == best_len:
                best_ways += ways
    if best_len:
        score += best_len * best_ways
    return score


@lru_cache(maxsize=1)
def rank_table() -> np.ndarray:
    """The 6,188-entry int16 table of rank-multiset scores.

    Five-of-a-kind rows are -1 because no physical hand can contain them.  The
    keep-table code never requests them: a rank with four copies already held
    contributes zero available starters.
    """
    table = np.empty(len(RANK_MULTISETS_5), dtype=np.int16)
    for i, multiset in enumerate(RANK_MULTISETS_5):
        counts = [0] * 14
        for r in multiset:
            counts[r] += 1
        table[i] = _rank_score_from_counts(counts)
    return table


RANK_TABLE = rank_table()


def rank_multiset_index(ranks: Iterable[int]) -> int:
    """Index of a sorted five-rank multiset in ``RANK_TABLE``."""
    return RANK_INDEX_5[tuple(sorted(ranks))]


def score5(cards: Sequence[int], starter: int, is_crib: bool = False) -> int:
    """Score four held cards plus a designated starter.

    ``cards`` are four dense card ids; ``starter`` is a fifth card id.  For a
    crib, a four-card flush scores zero unless the starter shares the suit.
    """
    if len(cards) != 4:
        raise ValueError("score5 needs exactly four held cards")
    all_cards = list(cards) + [starter]
    ranks = sorted(rank_of(c) for c in all_cards)
    score = int(RANK_TABLE[rank_multiset_index(ranks)])

    suits = [suit_of(c) for c in all_cards]
    if is_crib:
        if len(set(suits)) == 1:
            score += 5
    else:
        held_suits = suits[:4]
        if len(set(held_suits)) == 1:
            score += 4
            if suits[4] == held_suits[0]:
                score += 1

    starter_suit = suit_of(starter)
    if any(rank_of(c) == 11 and suit_of(c) == starter_suit for c in cards):
        score += 1
    return score


def score_five_set(cards5: Sequence[int], starter: int, is_crib: bool = False) -> int:
    """Convenience wrapper when the five cards are already enumerated."""
    five = list(cards5)
    five.remove(starter)
    return score5(five, starter, is_crib=is_crib)


PUBLISHED_HISTOGRAM = np.array(
    [
        1009008, 99792, 2813796, 505008, 2855676, 697508, 1800268, 751324,
        1137236, 361224, 388740, 51680, 317340, 19656, 90100, 9168, 58248,
        11196, 2708, 0, 8068, 2496, 444, 356, 3680, 0, 0, 0, 76, 4,
    ],
    dtype=np.int64,
)


def full_histogram(chunk: int = 4096) -> np.ndarray:
    """Histogram of all C(52,4)*48 = 12,994,800 (keep, starter) scores.

    This is the independent validation pinned by MathWorld/OEIS A066354.  It
    is vectorised but still enumerates the pairs honestly; it is not on the
    production path.
    """
    hist = np.zeros(30, dtype=np.int64)
    starts = np.array([rank_of(c) for c in range(52)], dtype=np.int8)
    suits = np.array([suit_of(c) for c in range(52)], dtype=np.int8)
    for chunk_cards in _chunks(itertools.combinations(range(52), 4), chunk):
        keep = np.array(chunk_cards, dtype=np.int8)
        n = keep.shape[0]
        kr = starts[keep]
        ks = suits[keep]
        # Rank-multiset index per keep.
        sorted_ranks = np.sort(kr, axis=1)
        m4_ids = np.array([RANK_INDEX_4[tuple(row)] for row in sorted_ranks], dtype=np.int16)
        for r in range(1, 14):
            five_idx = FIVE_INDEX_BY_FOUR_RANK[m4_ids, r]
            base = RANK_TABLE[five_idx]
            for suit in range(4):
                # One card of (rank r, suit) is available iff the keep lacks it.
                present = ((kr == r) & (ks == suit)).any(axis=1)
                count = np.where(present, 0, 1)
                if not count.any():
                    continue
                score = base.copy()
                all_same = (ks == ks[:, [0]]).all(axis=1)
                # Hand flush: four for the held flush against any starter, plus
                # one when the starter also shares the suit.
                score = score + np.where(all_same, 4, 0)
                score = score + np.where(all_same & (ks[:, 0] == suit), 1, 0)
                # Nobs: keep contains the jack of the starter's suit.
                has_jack = ((kr == 11) & (ks == suit)).any(axis=1)
                score = score + np.where(has_jack, 1, 0)
                score = np.where(count > 0, score, 0)
                hist += np.bincount(score, weights=count, minlength=30).astype(np.int64)
    return hist


def _chunks(iterable: Iterable, size: int):
    it = iter(iterable)
    while True:
        block = list(itertools.islice(it, size))
        if not block:
            break
        yield block
