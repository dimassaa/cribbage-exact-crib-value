"""Discard levels and the named policy cells.

Ties always break to the lexicographically smallest keep in (rank, suit)
order.  That rule is fixed in the preregistration and is what makes the
300-pair worker-count test meaningful: a different tie-break would change the
chosen keep on symmetric hands.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from fractions import Fraction
from typing import Sequence

import numpy as np

from .cards import rank_of
from .crib import (
    crib_ev,
    crib_ev_mc_batch,
    model_table,
    pair_index,
    schell_value,
    star_bonus,
)
from .keep_table import hand_ev_from_table, keep_table
from .scoring import score5


def _keeps(hand: Sequence[int]):
    """All 15 (keep, discard) splits in lexicographic keep order."""
    for keep in itertools.combinations(sorted(hand), 4):
        discard = tuple(c for c in hand if c not in keep)
        yield keep, discard


def _rank_pair_of(discard: Sequence[int]) -> tuple[int, int]:
    return rank_of(discard[0]), rank_of(discard[1])


def choose_discard(
    hand: Sequence[int],
    is_dealer: bool,
    level: str,
    model: str = "uniform",
    *,
    rng: np.random.Generator | None = None,
    m: int = 200,
) -> tuple[tuple[int, int], tuple[int, int, int, int], float]:
    """Choose a discard under one of the four fixed levels.

    ``level`` is one of ``hand``, ``add``, ``rank``, ``exact`` (and the
    decision-only ``star``).  Returns ``(discard_pair, keep, objective)``.
    """
    if len(hand) != 6 or len(set(hand)) != 6:
        raise ValueError("choose_discard needs six distinct cards")
    table = keep_table()
    sign = 1.0 if is_dealer else -1.0
    pool = [c for c in range(52) if c not in set(hand)]

    splits = list(_keeps(hand))
    keep_list = [k for k, _ in splits]
    discards = [d for _, d in splits]
    us = [float(hand_ev_from_table(table, k, d[0], d[1])) for k, d in splits]

    if level == "hand":
        terms = [0.0] * len(splits)
    elif level == "add":
        terms = [sign * schell_value(_rank_pair_of(d), is_dealer) for d in discards]
    elif level == "rank":
        tbl = model_table(model)
        terms = [sign * float(tbl[pair_index(*_rank_pair_of(d))]) for d in discards]
    elif level == "star":
        terms = [sign * star_bonus(_rank_pair_of(d)) for d in discards]
    elif level == "exact":
        if model in ("uniform", "mu0"):
            terms = [
                sign * crib_ev(d, pool, "uniform", focal_is_dealer=is_dealer)
                for d in discards
            ]
        elif model == "schell":
            terms = [sign * schell_value(_rank_pair_of(d), is_dealer) for d in discards]
        else:
            terms = sign * crib_ev_mc_batch(
                discards,
                pool,
                model,
                focal_is_dealer=is_dealer,
                m=m,
                rng=rng,
            )
    else:
        raise ValueError(f"unknown discard level {level!r}")

    objectives = [u + t for u, t in zip(us, terms)]
    best_i = 0
    for i in range(1, len(objectives)):
        if objectives[i] > objectives[best_i]:
            best_i = i
    return tuple(discards[best_i]), tuple(keep_list[best_i]), float(objectives[best_i])


def discard_exact(hand, is_dealer, model="uniform", **kwargs):
    """Exact conditional crib expectation level."""
    return choose_discard(hand, is_dealer, "exact", model, **kwargs)


def discard_rank(hand, is_dealer, model="uniform", **kwargs):
    """Rank-only model table level."""
    return choose_discard(hand, is_dealer, "rank", model, **kwargs)


def discard_heuristic(hand, is_dealer, rule):
    """Named fixed rule: ``hand``, ``add`` or ``star``."""
    return choose_discard(hand, is_dealer, rule)


def discard_objective(
    hand: Sequence[int],
    discard: Sequence[int],
    is_dealer: bool,
    level: str,
    model: str = "uniform",
    *,
    rng: np.random.Generator | None = None,
    m: int = 200,
) -> float:
    """Objective value of one specific discard under a level and model.

    Used by the decision-level census to price the loss of retaining the
    primary model's choice when the model changes.
    """
    keep = tuple(sorted(c for c in hand if c not in set(discard)))
    sign = 1.0 if is_dealer else -1.0
    table = keep_table()
    pool = [c for c in range(52) if c not in set(hand)]
    u = float(hand_ev_from_table(table, keep, discard[0], discard[1]))
    pair = _rank_pair_of(discard)
    if level == "hand":
        return u
    if level == "add":
        return u + sign * schell_value(pair, is_dealer)
    if level == "rank":
        return u + sign * float(model_table(model)[pair_index(*pair)])
    if level == "star":
        return u + sign * star_bonus(pair)
    if level == "exact":
        if model in ("uniform", "mu0"):
            return u + sign * crib_ev(discard, pool, "uniform", focal_is_dealer=is_dealer)
        if model == "schell":
            return u + sign * schell_value(pair, is_dealer)
        return u + sign * float(
            crib_ev_mc_batch(
                [discard],
                pool,
                model,
                focal_is_dealer=is_dealer,
                m=m,
                rng=rng,
            )[0]
        )
    raise ValueError(f"unknown discard level {level!r}")
