"""Belief sampling for the PIMC pegging check.

The posterior is the rules' own: at deal time the opponent's six cards are a
uniform six-subset of the 45 cards not in our hand and not the starter.  We
apply the declared ``D_add`` opponent policy and reject samples whose kept
four contradict cards the opponent has already played.
"""

from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np

from .discard import add_keep_matches


def unseen_deal_pool(our_hand: Sequence[int], starter: int) -> list[int]:
    """The 45 cards unseen at deal time from our information set."""
    excluded = set(our_hand) | {starter}
    return [c for c in range(52) if c not in excluded]


def _played_context(
    our_hand: Sequence[int], starter: int, played: Iterable[int]
) -> tuple[list[int], list[int]]:
    """Return the pool conditional on observed plays and the required kept cards.

    ``sample_many`` draws thousands of hands from one fixed information set, so
    the 45-card pool is built once per decision rather than once per attempt.
    """
    played_set = {int(c) for c in played}
    if len(played_set) > 4:
        raise ValueError("opponent cannot have played more than four kept cards")
    remaining = [c for c in unseen_deal_pool(our_hand, starter) if c not in played_set]
    return remaining, sorted(played_set)


def _draw_kept(
    remaining_pool: Sequence[int],
    required: Sequence[int],
    rng: np.random.Generator,
    *,
    opponent_is_dealer: bool,
) -> tuple[int, int, int, int] | None:
    """One rejection draw; ``None`` when ``D_add`` keeps a different four.

    The kept four are drawn first (including the cards already observed), then
    two discards are drawn and the declared opponent policy is applied.  This
    is the same exact posterior as drawing six cards and rejecting, but it
    never rejects because an observed card vanished from the keep.
    """
    kept = set(required) | {
        int(c)
        for c in rng.choice(
            np.asarray(remaining_pool, dtype=np.int8),
            size=4 - len(required),
            replace=False,
        )
    }
    rest = [c for c in remaining_pool if c not in kept]
    discards = rng.choice(np.asarray(rest, dtype=np.int8), size=2, replace=False)
    hand = sorted(kept) + [int(c) for c in discards]
    if add_keep_matches(hand, opponent_is_dealer, kept):
        return tuple(sorted(kept))
    return None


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
    remaining_pool, required = _played_context(our_hand, starter, played)
    for _ in range(max_attempts):
        kept = _draw_kept(
            remaining_pool, required, rng, opponent_is_dealer=opponent_is_dealer
        )
        if kept is not None:
            return kept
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
    remaining_pool, required = _played_context(our_hand, starter, played)
    samples = []
    attempts = 0
    # A single rejection loop per sample; the rate is accepted/(accepted+rejected).
    for _ in range(m):
        while True:
            attempts += 1
            kept = _draw_kept(
                remaining_pool, required, rng, opponent_is_dealer=opponent_is_dealer
            )
            if kept is not None:
                samples.append(kept)
                break
    return samples, m / max(attempts, 1)
