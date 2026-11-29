"""Exact best-response pegging and the greedy baseline.

The solver is a backward induction over the state
``(focal_hand, opponent_hand, count, history_suffix, last, turn)``.  The
opponent is fixed at ``P_greedy``; the focal player maximises its own pegging
differential.  Cards are canonicalised by rank because suits never matter
during the play, and the history suffix is truncated to seven ranks because no
pegging run can be longer (1+...+8 = 36 > 31).
"""

from __future__ import annotations

import itertools
import math
from functools import lru_cache
from typing import Callable, Sequence

from .cards import VAL, rank_of, suit_of

MAX_RUN = 7
VAL_BY_RANK = tuple([0] + [min(r, 10) for r in range(1, 14)])


def score_play(hist: Sequence[int], rank: int, new_count: int) -> int:
    """Points scored by the card just played.

    ``hist`` is the ordered rank history since the last reset (not including
    the new card).  Fifteen, thirty-one, pairs and the longest suffix run are
    all scored; 31 ends the phase but does not add a last-card point.
    """
    pts = 0
    if new_count == 15:
        pts += 2
    if new_count == 31:
        pts += 2

    # Pair / pair royal / double pair royal: trailing equal ranks.
    same = 1
    for previous in reversed(hist):
        if previous == rank:
            same += 1
        else:
            break
    if same >= 2:
        pts += same * (same - 1)

    # Only the longest suffix that is a permutation of consecutive distinct
    # ranks counts; shorter nested runs do not add points.
    seq = tuple(hist) + (rank,)
    for length in range(min(MAX_RUN, len(seq)), 2, -1):
        suffix = seq[-length:]
        if len(set(suffix)) == length and max(suffix) - min(suffix) == length - 1:
            pts += length
            break
    return pts


def legal_ranks(hand: Sequence[int], count: int) -> list[int]:
    """Ranks in ``hand`` that keep the running count at or below 31."""
    return [r for r in sorted(set(hand)) if count + VAL_BY_RANK[r] <= 31]


def _remove_one(hand: tuple[int, ...], rank: int) -> tuple[int, ...]:
    out = list(hand)
    out.remove(rank)
    return tuple(out)


def greedy_rank(hand: Sequence[int], count: int, hist: Sequence[int]) -> int:
    """Greedy card: maximise this card's points, ties by lowest rank."""
    best_rank = None
    best_score = -1
    for r in legal_ranks(hand, count):
        pts = score_play(hist, r, count + VAL_BY_RANK[r])
        if pts > best_score:
            best_score, best_rank = pts, r
    if best_rank is None:
        raise ValueError("no legal card")
    return best_rank


def _opponent_legal(hand: Sequence[int], count: int) -> bool:
    return bool(legal_ranks(hand, count))


def _fresh(turn: int) -> tuple:
    return 0, (), None, turn


def solve(
    focal_hand: Sequence[int],
    opp_hand: Sequence[int],
    count: int,
    hist: Sequence[int],
    last: int | None,
    turn: int,
    memo: dict,
) -> int:
    """Focal player's pegging differential from this state.

    ``turn=0`` means the focal player moves; ``turn=1`` means the fixed greedy
    opponent moves.  ``last`` records who played the last card (0 focal, 1
    opponent, None after a reset).  The returned value is focal points minus
    opponent points from the state onward.
    """
    key = (tuple(sorted(focal_hand)), tuple(sorted(opp_hand)), count, tuple(hist), last, turn)
    cached = memo.get(key)
    if cached is not None:
        return cached

    focal = tuple(sorted(focal_hand))
    opp = tuple(sorted(opp_hand))
    if not focal and not opp:
        memo[key] = 0
        return 0

    if turn == 0:
        legal = legal_ranks(focal, count)
        if legal:
            best = -10**9
            for r in legal:
                new_count = count + VAL_BY_RANK[r]
                new_focal = _remove_one(focal, r)
                pts = score_play(hist, r, new_count)
                if new_count == 31:
                    value = pts + solve(new_focal, opp, 0, (), None, 1, memo)
                elif not new_focal and not opp:
                    value = pts + 1  # final last-card point
                else:
                    value = pts + solve(new_focal, opp, new_count, (tuple(hist) + (r,))[-MAX_RUN:], 0, 1, memo)
                if value > best:
                    best = value
            memo[key] = best
            return best

        # Focal cannot play.
        if _opponent_legal(opp, count):
            value = solve(focal, opp, count, hist, last, 1, memo)
        else:
            if last is None:
                value = 0
            else:
                go = 1 if last == 0 else -1
                next_turn = 1 if last == 0 else 0
                value = go + solve(focal, opp, 0, (), None, next_turn, memo)
        memo[key] = value
        return value

    # Opponent's turn: fixed greedy policy.
    legal = legal_ranks(opp, count)
    if legal:
        r = greedy_rank(opp, count, hist)
        new_count = count + VAL_BY_RANK[r]
        new_opp = _remove_one(opp, r)
        pts = score_play(hist, r, new_count)
        if new_count == 31:
            value = -pts + solve(focal, new_opp, 0, (), None, 0, memo)
        elif not new_opp and not focal:
            value = -pts - 1  # opponent collects the last-card point
        else:
            value = -pts + solve(focal, new_opp, new_count, (tuple(hist) + (r,))[-MAX_RUN:], 1, 0, memo)
        memo[key] = value
        return value

    if _opponent_legal(focal, count):
        value = solve(focal, opp, count, hist, last, 0, memo)
    else:
        if last is None:
            value = 0
        else:
            go = 1 if last == 0 else -1
            next_turn = 1 if last == 0 else 0
            value = go + solve(focal, opp, 0, (), None, next_turn, memo)
    memo[key] = value
    return value


def focal_best_rank(
    focal_hand: Sequence[int],
    opp_hand: Sequence[int],
    count: int,
    hist: Sequence[int],
    last: int | None,
    memo: dict,
) -> int:
    """Best focal action assuming the opponent continues to play greedily."""
    focal = tuple(sorted(focal_hand))
    opp = tuple(sorted(opp_hand))
    best_rank = None
    best_value = -10**9
    for r in legal_ranks(focal, count):
        new_count = count + VAL_BY_RANK[r]
        new_focal = _remove_one(focal, r)
        pts = score_play(hist, r, new_count)
        if new_count == 31:
            value = pts + solve(new_focal, opp, 0, (), None, 1, memo)
        elif not new_focal and not opp:
            value = pts + 1
        else:
            value = pts + solve(new_focal, opp, new_count, (tuple(hist) + (r,))[-MAX_RUN:], 0, 1, memo)
        if value > best_value:
            best_value, best_rank = value, r
    if best_rank is None:
        raise ValueError("no legal focal card")
    return best_rank


def _enumerate_states(
    hand0: tuple[int, ...],
    hand1: tuple[int, ...],
    count: int,
    hist: tuple[int, ...],
    last: int | None,
    turn: int,
    seen: set,
) -> None:
    """Visit every legal state, not only a best-response path."""
    key = (tuple(sorted(hand0)), tuple(sorted(hand1)), count, hist, last, turn)
    if key in seen:
        return
    seen.add(key)
    if not hand0 and not hand1:
        return
    hand = hand0 if turn == 0 else hand1
    legal = legal_ranks(hand, count)
    if legal:
        for r in legal:
            new_hand = _remove_one(hand, r)
            new_count = count + VAL_BY_RANK[r]
            if new_count == 31:
                nh0, nh1 = (new_hand, hand1) if turn == 0 else (hand0, new_hand)
                _enumerate_states(nh0, nh1, 0, (), None, 1 - turn, seen)
            else:
                nh0, nh1 = (new_hand, hand1) if turn == 0 else (hand0, new_hand)
                _enumerate_states(nh0, nh1, new_count, (hist + (r,))[-MAX_RUN:], turn, 1 - turn, seen)
        return
    other = hand1 if turn == 0 else hand0
    if legal_ranks(other, count):
        _enumerate_states(hand0, hand1, count, hist, last, 1 - turn, seen)
    elif last is not None:
        _enumerate_states(hand0, hand1, 0, (), None, 1 - last, seen)


def state_count(hands: Sequence[Sequence[int]], leader: int = 0) -> int:
    """Exhaustive number of distinct legal pegging states for a matchup."""
    h0 = tuple(sorted(rank_of(c) for c in hands[0]))
    h1 = tuple(sorted(rank_of(c) for c in hands[1]))
    seen: set = set()
    _enumerate_states(h0, h1, 0, (), None, leader, seen)
    return len(seen)


def pegging_state_stats(hands: Sequence[Sequence[int]]) -> dict:
    """State-count diagnostics for one matchup."""
    n = state_count(hands)
    return {"states": n, "memo_entries": n}


def _pick_card(hand: Sequence[int], rank: int, used: set[int]) -> int:
    """Lowest-suit unused card of ``rank`` from the physical hand."""
    for c in sorted(hand):
        if c not in used and rank_of(c) == rank:
            return c
    raise ValueError(f"rank {rank} not available")


def play(
    hands: Sequence[Sequence[int]],
    leader: int = 0,
    rule: str | Callable | Sequence[str] = "greedy",
) -> tuple[int, int, list[dict]]:
    """Play one pegging phase-set and return both point totals and a trace.

    ``hands`` are physical card-id lists.  ``rule`` is ``greedy`` for both
    players, a pair of ``greedy``/``exact`` strings, or a callable
    ``(player, hand, count, hist) -> card`` used by scripted fixtures.
    """
    if isinstance(rule, str):
        rules = (rule, rule)
    elif isinstance(rule, (tuple, list)):
        rules = tuple(rule)
    else:
        rules = (rule, rule)

    physical = [list(hands[0]), list(hands[1])]
    ranks = [tuple(sorted(rank_of(c) for c in physical[0])), tuple(sorted(rank_of(c) for c in physical[1]))]
    used = [set(), set()]
    points = [0, 0]
    trace: list[dict] = []
    count = 0
    hist: tuple[int, ...] = ()
    last: int | None = None
    turn = leader
    memo: dict = {}

    while ranks[0] or ranks[1]:
        legal = legal_ranks(ranks[turn], count)
        if not legal:
            other = 1 - turn
            if legal_ranks(ranks[other], count):
                turn = other
                continue
            if last is None:
                break
            scorer = last
            points[scorer] += 1
            trace.append({"player": scorer, "rank": None, "points": 1, "count": count, "event": "go"})
            count, hist, last = 0, (), None
            turn = 1 - scorer
            continue

        rule_t = rules[turn]
        if callable(rule_t):
            card = rule_t(turn, physical[turn], count, hist)
            r = rank_of(card)
        elif rule_t == "greedy":
            r = greedy_rank(ranks[turn], count, hist)
        elif rule_t == "exact":
            if turn != 0:
                raise ValueError("exact best response is defined for the focal player only")
            r = focal_best_rank(ranks[0], ranks[1], count, hist, last, memo)
        else:
            raise ValueError(f"unknown pegging rule {rule_t!r}")

        if r not in legal:
            raise ValueError(f"illegal play rank {r} at count {count}")
        card = _pick_card(physical[turn], r, used[turn])
        used[turn].add(card)
        ranks[turn] = _remove_one(ranks[turn], r)
        new_count = count + VAL_BY_RANK[r]
        pts = score_play(hist, r, new_count)
        points[turn] += pts
        trace.append(
            {"player": turn, "card": card, "rank": r, "points": pts, "count": new_count}
        )

        if new_count == 31:
            count, hist, last = 0, (), None
            turn = 1 - turn
            continue
        last = turn
        hist = (hist + (r,))[-MAX_RUN:]
        if not ranks[0] and not ranks[1]:
            points[turn] += 1
            trace.append({"player": turn, "rank": None, "points": 1, "count": new_count, "event": "last"})
            break
        count = new_count
        turn = 1 - turn

    return points[0], points[1], trace


def play_greedy(hands: Sequence[Sequence[int]], leader: int = 0):
    """Convenience wrapper for the baseline pegging policy."""
    return play(hands, leader=leader, rule="greedy")


def action_values(
    focal_hand: Sequence[int],
    opp_hand: Sequence[int],
    count: int,
    hist: Sequence[int],
    last: int | None,
    memo: dict,
) -> dict[int, int]:
    """Focal action values against the fixed greedy opponent.

    Used by PIMC, which averages these values over sampled opponent hands
    instead of taking the best response to any one sample.
    """
    focal = tuple(sorted(focal_hand))
    opp = tuple(sorted(opp_hand))
    values: dict[int, int] = {}
    for r in legal_ranks(focal, count):
        new_count = count + VAL_BY_RANK[r]
        new_focal = _remove_one(focal, r)
        pts = score_play(hist, r, new_count)
        if new_count == 31:
            value = pts + solve(new_focal, opp, 0, (), None, 1, memo)
        elif not new_focal and not opp:
            value = pts + 1
        else:
            value = pts + solve(
                new_focal,
                opp,
                new_count,
                (tuple(hist) + (r,))[-MAX_RUN:],
                0,
                1,
                memo,
            )
        values[r] = value
    return values
