"""Independent reproduction of Martin's 8.293938 upper bound.

This path never touches the game loop or the discard policies.  It uses the
conditioning lemma to turn each (hand, keep) into rank-table lookups, then
takes the maximum over the fifteen keeps for every one of the 20,358,520
six-card hands.
"""

from __future__ import annotations

import itertools
from fractions import Fraction
from math import comb

import numpy as np

from cribbage.cards import RANK, SUIT
from cribbage.keep_table import colex_index, keep_table
from cribbage.scoring import RANK_MULTISETS_5, RANK_TABLE, RANK_INDEX_5

N_HANDS = comb(52, 6)
EXPECTED_NUMERATOR = 7_767_205_480
EXPECTED_DENOMINATOR = 936_491_920  # 46 * 20,358,520
EXPECTED_VALUE = Fraction(EXPECTED_NUMERATOR, EXPECTED_DENOMINATOR)

# Dense lookup from a packed five-rank key to the rank-table row.
KEY_SPACE = 14**5
KEY_TABLE = np.full(KEY_SPACE, -1, dtype=np.int16)
for _i, _m in enumerate(RANK_MULTISETS_5):
    _key = 0
    for _r in _m:
        _key = _key * 14 + _r
    KEY_TABLE[_key] = _i

# Small combination table for colex ranking of four card ids.
COMB = np.zeros((52, 5), dtype=np.int64)
for _n in range(52):
    for _k in range(5):
        COMB[_n, _k] = comb(_n, _k)

KEEP_MASKS = list(itertools.combinations(range(6), 4))
DISCARD_MASKS = [tuple(i for i in range(6) if i not in mask) for mask in KEEP_MASKS]


def _pack_five(ranks: np.ndarray) -> np.ndarray:
    key = np.zeros(ranks.shape[0], dtype=np.int64)
    for i in range(5):
        key = key * 14 + ranks[:, i]
    return key


def martin_value(limit: int | None = None, chunk: int = 50_000) -> Fraction:
    """Return Martin's exact average maximum-hand expectation as a Fraction."""
    T = keep_table()
    total_num = 0
    count = 0
    iterator = itertools.combinations(range(52), 6)
    while True:
        block = list(itertools.islice(iterator, chunk))
        if not block:
            break
        if limit is not None and count + len(block) > limit:
            block = block[: max(0, limit - count)]
            if not block:
                break
        hands = np.array(block, dtype=np.int8)
        ranks = RANK[hands]
        suits = SUIT[hands]
        best = np.full(hands.shape[0], -10**9, dtype=np.int32)
        for keep_mask, discard_mask in zip(KEEP_MASKS, DISCARD_MASKS):
            keep_cards = np.sort(hands[:, keep_mask], axis=1)
            discard_cards = hands[:, discard_mask]
            keep_ranks = np.sort(ranks[:, keep_mask], axis=1)
            keep_suits = suits[:, keep_mask]
            colex = (
                COMB[keep_cards[:, 0], 1]
                + COMB[keep_cards[:, 1], 2]
                + COMB[keep_cards[:, 2], 3]
                + COMB[keep_cards[:, 3], 4]
            )
            tval = T[colex].astype(np.int32)
            subtotal = tval.copy()
            for j in range(2):
                starter = discard_cards[:, j]
                starter_rank = RANK[starter]
                starter_suit = SUIT[starter]
                five = np.concatenate([keep_ranks, starter_rank[:, None]], axis=1)
                five = np.sort(five, axis=1)
                rank_score = RANK_TABLE[KEY_TABLE[_pack_five(five)]].astype(np.int32)
                monochrome = (keep_suits == keep_suits[:, [0]]).all(axis=1)
                flush = np.where(monochrome, 4, 0) + np.where(
                    monochrome & (starter_suit == keep_suits[:, 0]), 1, 0
                )
                nobs = np.any(
                    (keep_ranks == 11) & (keep_suits == starter_suit[:, None]), axis=1
                ).astype(np.int32)
                subtotal -= rank_score + flush + nobs
            best = np.maximum(best, subtotal)
        total_num += int(best.sum())
        count += len(block)
        if limit is not None and count >= limit:
            break
        if count % 1_000_000 < chunk:
            print(f"  martin_value: {count:,} hands", flush=True)
    return Fraction(total_num, 46 * count)


def martin_rounding(value: Fraction) -> float:
    return round(float(value), 6)


if __name__ == "__main__":
    value = martin_value()
    print(value)
    print(f"{float(value):.12f}")
    print(f"6 dp: {martin_rounding(value)}")
    print(f"matches expected: {value == EXPECTED_VALUE}")
