"""One complete two-player six-card cribbage game to 121."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Sequence

import numpy as np

from .belief import sample_many
from .cards import RANK, rank_of, suit_of
from .discard import choose_discard
from .pegging import (
    MAX_RUN,
    VAL_BY_RANK,
    action_values,
    greedy_rank,
    legal_ranks,
    play as play_pegging,
    score_play,
    solve,
)
from .policies import Policy
from .scoring import score5

TARGET = 121


@dataclass
class GameRecord:
    """Final score, number of deals, and the per-deal audit trail."""

    score: tuple[int, int]
    deals: int
    per_deal: list[dict] = field(default_factory=list)


def _award(
    scores: list[int],
    awards: list[dict],
    player: int,
    points: int,
    event: str,
    detail: dict | None = None,
) -> bool:
    """Award points with the per-award 121 cap.  Returns True when the game ends."""
    if points <= 0 or scores[player] >= TARGET:
        return scores[player] >= TARGET
    applied = min(points, TARGET - scores[player])
    scores[player] += applied
    entry = {"player": player, "points": applied, "raw_points": points, "event": event}
    if detail:
        entry.update(detail)
    awards.append(entry)
    return scores[player] >= TARGET


def _physical_rank_card(hand: Sequence[int], rank: int, used: set[int]) -> int:
    for c in sorted(hand):
        if c not in used and rank_of(c) == rank:
            return c
    raise ValueError(f"rank {rank} unavailable")


def _play_pimc(
    hands: Sequence[Sequence[int]],
    leader: int,
    *,
    our_original_hand: Sequence[int],
    starter: int,
    opponent_is_dealer: bool,
    rng: np.random.Generator,
    m: int,
) -> tuple[int, int, list[dict], float]:
    """Belief-based pegging for the focal player, greedy opponent.

    The opponent's hidden kept cards are sampled from the deal-time posterior;
    each legal focal action is scored against every sample and the highest mean
    action value is played.  Returns both totals, the trace and the mean
    acceptance rate.
    """
    physical = [list(hands[0]), list(hands[1])]
    ranks = [
        tuple(sorted(rank_of(c) for c in physical[0])),
        tuple(sorted(rank_of(c) for c in physical[1])),
    ]
    used = [set(), set()]
    points = [0, 0]
    trace: list[dict] = []
    count, hist, last, turn = 0, (), None, leader
    opponent_played: set[int] = set()
    acceptance_rates: list[float] = []

    while ranks[0] or ranks[1]:
        legal = legal_ranks(ranks[turn], count)
        if not legal:
            other = 1 - turn
            if legal_ranks(ranks[other], count):
                turn = other
                continue
            if last is None:
                break
            points[last] += 1
            trace.append({"player": last, "rank": None, "points": 1, "count": count, "event": "go"})
            scorer = last
            count, hist, last = 0, (), None
            turn = 1 - scorer
            continue

        if turn == 0:
            samples, rate = sample_many(
                our_original_hand,
                starter,
                rng,
                m,
                opponent_is_dealer=opponent_is_dealer,
                played=opponent_played,
            )
            acceptance_rates.append(rate)
            totals: dict[int, float] = {r: 0.0 for r in legal}
            # One memo for the whole decision: samples are independent draws,
            # and duplicate draws (common late in a phase) reuse the exact
            # subgame values instead of re-solving them.
            memo: dict = {}
            for kept in samples:
                remaining = tuple(sorted(rank_of(c) for c in kept if c not in opponent_played))
                # The sample must be consistent with the number of cards the
                # opponent still holds; otherwise it cannot be the current hand.
                if len(remaining) != len(ranks[1]):
                    continue
                values = action_values(ranks[0], remaining, count, hist, last, memo)
                for r in legal:
                    totals[r] += values.get(r, -10**6)
            best_rank = max(legal, key=lambda r: (totals[r], -r))
            r = best_rank
        else:
            r = greedy_rank(ranks[turn], count, hist)

        if r not in legal:
            raise ValueError("PIMC chose an illegal card")
        card = _physical_rank_card(physical[turn], r, used[turn])
        used[turn].add(card)
        if turn == 1:
            opponent_played.add(card)
        lst = list(ranks[turn])
        lst.remove(r)
        ranks[turn] = tuple(lst)
        new_count = count + VAL_BY_RANK[r]
        pts = score_play(hist, r, new_count)
        points[turn] += pts
        trace.append({"player": turn, "card": card, "rank": r, "points": pts, "count": new_count})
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

    return points[0], points[1], trace, float(np.mean(acceptance_rates)) if acceptance_rates else 1.0


def _pegging(
    hands: Sequence[Sequence[int]],
    leader: int,
    p0: Policy,
    p1: Policy,
    *,
    our_original_hand: Sequence[int],
    starter: int,
    dealer: int,
    rng: np.random.Generator,
    pimc_m: int = 32,
) -> tuple[int, int, list[dict], float]:
    if p0.pegging == "pimc":
        return _play_pimc(
            hands,
            leader,
            our_original_hand=our_original_hand,
            starter=starter,
            opponent_is_dealer=(dealer == 1),
            rng=rng,
            m=pimc_m,
        )
    if p1.pegging == "pimc":
        # Mirror the roles, then swap the totals back.
        a, b, trace, rate = _play_pimc(
            [hands[1], hands[0]],
            1 - leader,
            our_original_hand=our_original_hand,
            starter=starter,
            opponent_is_dealer=(dealer == 0),
            rng=rng,
            m=pimc_m,
        )
        swapped = []
        for entry in trace:
            e = dict(entry)
            if "player" in e:
                e["player"] = 1 - e["player"]
            swapped.append(e)
        return b, a, swapped, rate
    if p0.pegging == "exact" and p1.pegging == "greedy":
        a, b, trace = play_pegging(hands, leader=leader, rule=("exact", "greedy"))
        return a, b, trace, 1.0
    if p0.pegging == "greedy" and p1.pegging == "exact":
        b, a, trace = play_pegging([hands[1], hands[0]], leader=1 - leader, rule=("exact", "greedy"))
        swapped = []
        for entry in trace:
            e = dict(entry)
            if "player" in e:
                e["player"] = 1 - e["player"]
            swapped.append(e)
        return a, b, swapped, 1.0
    a, b, trace = play_pegging(hands, leader=leader, rule=("greedy", "greedy"))
    return a, b, trace, 1.0


def play_game(
    policy0: Policy,
    policy1: Policy,
    seed: int | np.random.SeedSequence,
    *,
    deck_source: Callable[[int], Sequence[int]] | None = None,
    start_scores: tuple[int, int] = (0, 0),
    max_deals: int = 200,
    pimc_m: int = 32,
    discard_m: int = 200,
) -> GameRecord:
    """Play one game to 121.

    ``deck_source`` is a test hook: it returns the 52-card order for a deal.
    Production calls shuffle the shared per-pair stream inside this function.
    """
    rng = np.random.default_rng(seed)
    scores = [start_scores[0], start_scores[1]]
    per_deal: list[dict] = []
    deal_index = 0

    while max(scores) < TARGET and deal_index < max_deals:
        dealer = deal_index % 2
        if deck_source is None:
            deck = list(rng.permutation(52))
        else:
            deck = list(deck_source(deal_index))
        dealt0 = deck[0:12:2]
        dealt1 = deck[1:12:2]
        stock = deck[12:]
        starter = stock[0]
        hands = [dealt0, dealt1]

        discards = []
        keeps = []
        for seat, policy in enumerate((policy0, policy1)):
            is_dealer = seat == dealer
            pair, keep, _ = choose_discard(
                hands[seat],
                is_dealer,
                policy.discard,
                policy.model,
                rng=rng,
                m=discard_m,
            )
            discards.append(pair)
            keeps.append(list(keep))
        crib = list(discards[0]) + list(discards[1])

        scores_before = tuple(scores)
        awards: list[dict] = []
        details: dict = {
            "deal": deal_index,
            "dealer": dealer,
            "starter": starter,
            "dealt": [list(dealt0), list(dealt1)],
            "discards": [list(discards[0]), list(discards[1])],
            "keeps": [list(keeps[0]), list(keeps[1])],
            "awards": awards,
            "show_order": [],
        }

        # His heels: dealer scores immediately when the starter is a jack.
        heels_dealer = rank_of(starter) == 11
        details["heels"] = 2 if heels_dealer else 0
        if heels_dealer:
            ended = _award(scores, awards, dealer, 2, "heels")
            if ended:
                details["scores_before"] = scores_before
                details["scores_after"] = tuple(scores)
                per_deal.append(details)
                deal_index += 1
                break

        leader = 1 - dealer
        p0_pts, p1_pts, trace, acceptance = _pegging(
            keeps,
            leader,
            policy0,
            policy1,
            our_original_hand=hands[0],
            starter=starter,
            dealer=dealer,
            rng=rng,
            pimc_m=pimc_m,
        )
        details["pegging_points"] = [p0_pts, p1_pts]
        details["pegging_acceptance"] = acceptance
        details["pegging_trace"] = trace
        ended = False
        for entry in trace:
            if entry.get("points", 0):
                ended = _award(
                    scores,
                    awards,
                    entry["player"],
                    entry["points"],
                    "pegging",
                    {"rank": entry.get("rank")},
                )
                if ended:
                    break
        if ended:
            details["scores_before"] = scores_before
            details["scores_after"] = tuple(scores)
            per_deal.append(details)
            deal_index += 1
            break

        # Show order is normative: pone hand, dealer hand, dealer crib, with a
        # 121 check after every single award.
        pone = 1 - dealer
        show_items = [
            (pone, score5(keeps[pone], starter, is_crib=False), "pone_hand"),
            (dealer, score5(keeps[dealer], starter, is_crib=False), "dealer_hand"),
            (dealer, score5(crib, starter, is_crib=True), "crib"),
        ]
        details["show"] = [
            {"player": p, "points": pts, "kind": kind} for p, pts, kind in show_items
        ]
        details["crib_points"] = show_items[2][1]
        for player, points, kind in show_items:
            details["show_order"].append(kind)
            if _award(scores, awards, player, points, kind):
                ended = True
                break

        details["scores_before"] = scores_before
        details["scores_after"] = tuple(scores)
        per_deal.append(details)
        deal_index += 1

    return GameRecord(score=(scores[0], scores[1]), deals=deal_index, per_deal=per_deal)
