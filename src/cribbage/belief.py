"""Belief sampling for the PIMC pegging check.

The posterior is the rules' own: at deal time the opponent's six cards are a
uniform six-subset of the 45 cards not in our hand and not the starter.  We
apply the declared ``D_add`` opponent policy and reject samples whose kept
four contradict cards the opponent has already played.
"""

from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np

from .cards import rank_of
from .discard import choose_discard


def unseen_deal_pool(our_hand: Sequence[int], starter: int) -> list[int]:
    """The 45 cards unseen at deal time from our information set."""
    excluded = set(our_hand) | {starter}
    return [c for c in range(52) if c not in excluded]


def sample_opponent_hand(
    our_hand: Sequence[int],
    starter: int,
    rng: np.random.Generator,
    *,
    opponent_is_dealer: bool,
    played: Iterable[int] = (),
    max_attempts: int = 200,
) -> tuple[int, int, int, int]:
    """Rejection-sample the opponent's kept four cards.

    Raises after ``max_attempts`` rejections; the acceptance rate is reported
    by the campaign so a bad posterior implementation cannot hide.
    """
    pool = np.asarray(unseen_deal_pool(our_hand, starter), dtype=np.int8)
    played_set = {int(c) for c in played}
    required = sorted(played_set)
    if len(required) > 4:
        raise ValueError("opponent cannot have played more than four kept cards")
    # Sample the kept four conditional on the observed plays, then reconstruct
    # an original six-card hand and reject unless D_add picks that same keep.
    # The naive alternative (sample six, reject unless all played cards are in
    # the keep) has acceptance ~C(4,p)/C(45,p) and is unusable after two plays.
    remaining_pool = [int(c) for c in pool if int(c) not in played_set]
    for _ in range(max_attempts):
        extra = rng.choice(
            np.asarray(remaining_pool, dtype=np.int8),
            size=4 - len(required),
            replace=False,
        )
        kept = set(required) | {int(c) for c in extra}
        rest = [c for c in remaining_pool if c not in kept]
        discards = rng.choice(np.asarray(rest, dtype=np.int8), size=2, replace=False)
        hand = sorted(kept) + [int(c) for c in discards]
        _pair, chosen_keep, _value = choose_discard(hand, opponent_is_dealer, "add", "uniform")
        if set(int(c) for c in chosen_keep) == kept:
            return tuple(sorted(kept))
    raise RuntimeError("rejection sampler failed to match the declared opponent policy")


def sample_many(
    our_hand: Sequence[int],
    starter: int,
    rng: np.random.Generator,
    m: int,
    *,
    opponent_is_dealer: bool,
    played: Iterable[int] = (),
) -> tuple[list[tuple[int, int, int, int]], float]:
    """Return ``m`` accepted samples and the empirical acceptance rate."""
    samples = []
    attempts = 0
    played = tuple(played)
    # A single rejection loop per sample; the rate is accepted/(accepted+rejected).
    for _ in range(m):
        while True:
            attempts += 1
            try:
                samples.append(
                    sample_opponent_hand(
                        our_hand,
                        starter,
                        rng,
                        opponent_is_dealer=opponent_is_dealer,
                        played=played,
                        max_attempts=1,
                    )
                )
                break
            except RuntimeError:
                continue
    return samples, m / max(attempts, 1)
