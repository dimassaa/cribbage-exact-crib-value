"""Exact crib expectation under the uniform opponent-discard model, plus
Monte Carlo variants used by the sensitivity arm.

The primary closed form is exact for the declared model: the three scored
cards outside our discard are a uniform three-subset of the 46 unseen cards,
and the rank, flush and nobs terms are disjoint.  The alternative models are
deliberately Monte Carlo; their draws are seeded and their M is recorded in the
model-table data file.
"""

from __future__ import annotations

import itertools
import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np

from .cards import RANK, SUIT, card_id, rank_of, suit_of
from .scoring import RANK_INDEX_5, RANK_TABLE, rank_multiset_index

DATA = Path(__file__).resolve().parent / "data"

PAIRS: tuple[tuple[int, int], ...] = tuple(
    (a, b) for a in range(1, 14) for b in range(a, 14)
)
PAIR_INDEX = {pair: i for i, pair in enumerate(PAIRS)}
TRIPLES: tuple[tuple[int, ...], ...] = tuple(
    itertools.combinations_with_replacement(range(1, 14), 3)
)
TRIPLE_INDEX = {m: i for i, m in enumerate(TRIPLES)}

# Precomputed index of the five-rank multiset formed by each rank pair and
# three-rank multiset.  Shape (91, 455); this is the 41,405-entry table.
PAIR_TRIPLE_INDEX = np.empty((len(PAIRS), len(TRIPLES)), dtype=np.int16)
for _i, _pair in enumerate(PAIRS):
    for _j, _triple in enumerate(TRIPLES):
        PAIR_TRIPLE_INDEX[_i, _j] = RANK_INDEX_5[tuple(sorted(_pair + _triple))]

PAIR_TRIPLE_SCORE = RANK_TABLE[PAIR_TRIPLE_INDEX]


def rank_pair(a: int, b: int) -> tuple[int, int]:
    """Canonical unordered rank pair."""
    return (a, b) if a <= b else (b, a)


def pair_index(a: int, b: int) -> int:
    return PAIR_INDEX[rank_pair(a, b)]


@lru_cache(maxsize=1)
def _schell() -> dict:
    with open(DATA / "schell_tables.json", encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def _stars() -> dict:
    with open(DATA / "star_classes.json", encoding="utf-8") as fh:
        return json.load(fh)


def schell_value(pair: Sequence[int], is_dealer: bool) -> float:
    """Schell's published rank-pair crib value for our own or opponent crib."""
    a, b = rank_pair(pair[0], pair[1])
    key = "own" if is_dealer else "opponent"
    return float(_schell()[key][a - 1][b - 1])


def star_bonus(pair: Sequence[int]) -> float:
    """Schell's star class bonus (decision-level ``D_star`` only)."""
    a, b = rank_pair(pair[0], pair[1])
    classes = _stars()["classes"]
    return float(classes.get(f"{a}-{b}", 0.0))


def crib_rank_weights(pool: Sequence[int]) -> np.ndarray:
    """Exact weights of the 455 three-rank multisets in a 46-card pool."""
    counts = np.bincount([rank_of(c) for c in pool], minlength=14)
    weights = np.zeros(len(TRIPLES), dtype=np.float64)
    denominator = math.comb(46, 3)
    for j, triple in enumerate(TRIPLES):
        w = 1
        for r in set(triple):
            k = triple.count(r)
            if counts[r] < k:
                w = 0
                break
            w *= math.comb(int(counts[r]), k)
        weights[j] = w / denominator
    return weights


def _crib_exact(d: Sequence[int], pool: Sequence[int], weights: np.ndarray) -> float:
    d_ranks = tuple(sorted(rank_of(c) for c in d))
    pidx = pair_index(d_ranks[0], d_ranks[1])
    rank_part = float(np.dot(weights, PAIR_TRIPLE_SCORE[pidx]))

    value = rank_part

    # Five-card crib flush: both discard cards and all three unseen cards share
    # one suit.  A four-card crib flush scores zero by rule.
    if suit_of(d[0]) == suit_of(d[1]):
        t = suit_of(d[0])
        n_t = sum(1 for c in pool if suit_of(c) == t)
        if n_t >= 3:
            value += 5.0 * math.comb(n_t, 3) / math.comb(46, 3)

    # His nobs.  The four suit events are disjoint by the starter's suit.
    pool_set = set(pool)
    d_set = set(d)
    for t in range(4):
        jack = card_id(11, t)
        n_t = sum(1 for c in pool if suit_of(c) == t)
        if jack in d_set:
            value += n_t / 46.0
        elif jack in pool_set:
            value += (2.0 / 46.0) * ((n_t - 1) / 45.0)
    return value


def _expected_crib_score(cards4: Sequence[int], starters: Sequence[int]) -> float:
    """Exact mean crib score over a starter list (used by the oracle model).

    The rank part is aggregated by rank, and flush/nobs are O(1) suit counts,
    so this is the same closed form used by the keep table rather than 44
    five-card scorer calls per candidate oracle discard.
    """
    if not starters:
        return 0.0
    n = len(starters)
    base_ranks = sorted(rank_of(c) for c in cards4)
    rank_counts = np.bincount([rank_of(c) for c in starters], minlength=14)
    total = 0
    for r in range(1, 14):
        avail = int(rank_counts[r])
        if avail <= 0:
            continue
        idx = RANK_INDEX_5[tuple(sorted(tuple(base_ranks) + (r,)))]
        total += avail * int(RANK_TABLE[idx])
    suits = [suit_of(c) for c in cards4]
    if len(set(suits)) == 1:
        t = suits[0]
        total += 5 * sum(1 for c in starters if suit_of(c) == t)
    for t in range(4):
        jack = card_id(11, t)
        if jack in set(cards4):
            total += sum(1 for c in starters if suit_of(c) == t)
    return total / n


def score_crib_four(cards4: Sequence[int], starter: int) -> int:
    """Score a four-card crib plus starter without importing the scorer loop."""
    ranks = sorted(rank_of(c) for c in list(cards4) + [starter])
    score = int(RANK_TABLE[rank_multiset_index(ranks)])
    if len({suit_of(c) for c in list(cards4) + [starter]}) == 1:
        score += 5
    st = suit_of(starter)
    if any(rank_of(c) == 11 and suit_of(c) == st for c in cards4):
        score += 1
    return score


def crib_ev(
    d: Sequence[int],
    pool: Sequence[int],
    model: str = "uniform",
    *,
    focal_is_dealer: bool | None = None,
    rng: np.random.Generator | None = None,
    m: int = 200,
) -> float:
    """Crib expectation for discard ``d`` from the declared model.

    ``model`` is ``uniform``/``mu0`` (exact), ``self``/``mu1`` (self-interested
    opponent), ``adversarial``/``mu2`` (oracle bound), or ``schell`` (the
    published table, used only to prove the addition-method tautology).
    """
    if model in ("uniform", "mu0"):
        return _crib_exact(d, pool, crib_rank_weights(pool))
    if model == "schell":
        if focal_is_dealer is None:
            raise ValueError("schell model needs focal_is_dealer")
        return schell_value([rank_of(d[0]), rank_of(d[1])], focal_is_dealer)
    if model in ("self", "mu1", "adversarial", "mu2"):
        if focal_is_dealer is None:
            raise ValueError("model-dependent crib value needs focal_is_dealer")
        return float(
            crib_ev_mc_batch(
                [d],
                pool,
                model,
                focal_is_dealer=focal_is_dealer,
                m=m,
                rng=rng,
            )[0]
        )
    raise ValueError(f"unknown crib model {model!r}")


def _opponent_discard(hand: Sequence[int], is_dealer: bool) -> tuple[int, int]:
    from .discard import choose_discard

    pair, _keep, _value = choose_discard(hand, is_dealer, "add", "uniform")
    return pair


def crib_ev_mc_batch(
    discards: Sequence[Sequence[int]],
    pool: Sequence[int],
    model: str,
    *,
    focal_is_dealer: bool,
    m: int,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Common-random-number Monte Carlo for all candidate discards of one hand.

    For the self-interested model the opponent hand and its discard are drawn
    once and shared by every candidate, exactly as §3.6 requires.  For the
    oracle model the same candidate discard pairs are shared, but the oracle
    picks the minimum per candidate because it sees our discard.
    """
    rng = rng or np.random.default_rng(0)
    pool_arr = np.asarray(pool, dtype=np.int8)
    out = np.zeros(len(discards), dtype=np.float64)

    if model in ("self", "mu1"):
        opp_dealer = not focal_is_dealer
        opp_hands = [rng.choice(pool_arr, size=6, replace=False) for _ in range(m)]
        u_pairs = [_opponent_discard(h, opp_dealer) for h in opp_hands]
        starters = []
        for u in u_pairs:
            remaining = np.array([c for c in pool if c not in u], dtype=np.int8)
            starters.append(int(rng.choice(remaining)))
        for i, d in enumerate(discards):
            total = 0.0
            for u, s in zip(u_pairs, starters):
                total += score_crib_four(list(d) + list(u), s)
            out[i] = total / m
        return out

    if model in ("adversarial", "mu2"):
        candidates = [rng.choice(pool_arr, size=2, replace=False) for _ in range(m)]
        for i, d in enumerate(discards):
            best = math.inf
            for u in candidates:
                remaining = [c for c in pool if c not in u]
                value = _expected_crib_score(list(d) + list(u), remaining)
                if value < best:
                    best = value
            out[i] = best
        return out

    raise ValueError(f"unknown Monte Carlo crib model {model!r}")


def _sample_rank_triple(counts: np.ndarray, rng: np.random.Generator) -> tuple[int, int, int]:
    """Draw three ranks without replacement from a rank-count vector."""
    c = counts.copy()
    picked = []
    for _ in range(3):
        total = c[1:].sum()
        x = rng.integers(0, total)
        cum = 0
        for r in range(1, 14):
            cum += c[r]
            if x < cum:
                picked.append(r)
                c[r] -= 1
                break
    return tuple(picked)


@lru_cache(maxsize=1)
def uniform_model_table(m: int = 2000, seed: int = 20261129) -> np.ndarray:
    """Rank-only crib table implied by the uniform model.

    Averaged over all six-card hands containing the rank pair, the three scored
    cards outside our discard are a uniform three-subset of the fifty cards not
    discarded.  Suit corrections are deliberately excluded: this is the
    rank-only table used by ``D_rank``.
    """
    rng = np.random.default_rng(seed)
    out = np.zeros(len(PAIRS), dtype=np.float64)
    for i, (a, b) in enumerate(PAIRS):
        counts = np.full(14, 4, dtype=np.int32)
        counts[0] = 0
        counts[a] -= 1
        counts[b] -= 1
        total = 0
        for _ in range(m):
            triple = _sample_rank_triple(counts, rng)
            total += int(RANK_TABLE[RANK_INDEX_5[tuple(sorted((a, b) + triple))]])
        out[i] = total / m
    return out


@lru_cache(maxsize=1)
def _model_tables() -> dict:
    path = DATA / "model_tables.json"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def model_table(model: str, m: int = 2000, seed: int = 20261129) -> np.ndarray:
    """Return the 91-entry rank-only table for a crib model."""
    if model in ("uniform", "mu0"):
        return uniform_model_table(m=m, seed=seed)
    data = _model_tables()
    key = {"self": "mu1", "mu1": "mu1", "adversarial": "mu2", "mu2": "mu2"}.get(model)
    if key is None:
        raise ValueError(f"unknown model {model!r}")
    if key in data:
        return np.asarray(data[key]["values"], dtype=np.float64)
    return uniform_model_table(m=m, seed=seed)


def rank_table_from_model(model: str, m: int, seed: int) -> np.ndarray:
    """Generate a rank-only model table by simulation.

    This is the offline entry point used by ``scripts/build_model_tables.py``.
    The uniform model has a cheaper exact-in-the-limit sampler; the two
    alternative models are simulated through the declared opponent policy.
    """
    if model in ("uniform", "mu0"):
        return uniform_model_table(m=m, seed=seed)
    rng = np.random.default_rng(seed)
    out = np.zeros(len(PAIRS), dtype=np.float64)
    for i, (a, b) in enumerate(PAIRS):
        total = 0.0
        for _ in range(m):
            d = _sample_pair_cards(a, b, rng)
            remaining = [c for c in range(52) if c not in d]
            opp = rng.choice(np.asarray(remaining, dtype=np.int8), size=6, replace=False)
            if model in ("self", "mu1"):
                u = _opponent_discard(opp, is_dealer=True)
            else:
                candidates = [rng.choice(np.asarray(remaining, dtype=np.int8), size=2, replace=False) for _ in range(16)]
                u = min(candidates, key=lambda pair: _expected_crib_rank(list(d) + list(pair)))
            rest = [c for c in remaining if c not in u]
            s = int(rng.choice(np.asarray(rest, dtype=np.int8)))
            ranks = sorted(rank_of(c) for c in list(d) + list(u) + [s])
            total += int(RANK_TABLE[rank_multiset_index(ranks)])
        out[i] = total / m
    return out


def _sample_pair_cards(a: int, b: int, rng: np.random.Generator) -> tuple[int, int]:
    suits = list(rng.permutation(4))
    if a == b:
        return card_id(a, int(suits[0])), card_id(b, int(suits[1]))
    return card_id(a, int(suits[0])), card_id(b, int(suits[1]))


def _expected_crib_rank(cards4: Sequence[int]) -> float:
    """Mean rank score over all available starters, rank table only."""
    ranks = sorted(rank_of(c) for c in cards4)
    counts = np.bincount(ranks, minlength=14)
    total = 0
    n = 0
    for r in range(1, 14):
        avail = 4 - counts[r]
        if avail <= 0:
            continue
        idx = RANK_INDEX_5[tuple(sorted(tuple(ranks) + (r,)))]
        total += avail * int(RANK_TABLE[idx])
        n += avail
    return total / n
