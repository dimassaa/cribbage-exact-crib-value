"""Game loop: heels, rotation, 121 stops, show order, conservation."""

from __future__ import annotations

from cribbage.game import play_game
from cribbage.policies import POLICY_AG

from conftest import C


def _deck(seat0, seat1, starter):
    deck = [None] * 52
    for i, card in enumerate(seat0):
        deck[2 * i] = card
    for i, card in enumerate(seat1):
        deck[2 * i + 1] = card
    deck[12] = starter
    used = {c for c in deck if c is not None}
    rest = [c for c in range(52) if c not in used]
    it = iter(rest)
    for i in range(52):
        if deck[i] is None:
            deck[i] = next(it)
    return deck


def test_heels_awards_two_to_dealer():
    deck = _deck(
        [C("2C"), C("3D"), C("4H"), C("6S"), C("7C"), C("8D")],
        [C("2D"), C("3C"), C("4S"), C("6D"), C("7H"), C("8C")],
        C("JS"),
    )
    record = play_game(POLICY_AG, POLICY_AG, 1, deck_source=lambda i: deck)
    first = record.per_deal[0]
    assert first["heels"] == 2
    assert first["awards"][0]["event"] == "heels"
    assert first["awards"][0]["player"] == first["dealer"] == 0


def test_dealer_alternates():
    record = play_game(POLICY_AG, POLICY_AG, 1)
    dealers = [d["dealer"] for d in record.per_deal]
    assert dealers == [i % 2 for i in range(len(dealers))]


def test_game_stops_at_121_during_pegging():
    deck = _deck(
        [C("10S"), C("2C"), C("3D"), C("4H"), C("6S"), C("7C")],
        [C("5H"), C("2D"), C("3C"), C("4S"), C("6D"), C("7H")],
        C("9C"),
    )
    record = play_game(POLICY_AG, POLICY_AG, 1, deck_source=lambda i: deck, start_scores=(120, 0))
    assert record.score[0] == 121
    assert record.deals == 1
    assert "show" not in record.per_deal[0]


def test_game_stops_at_121_during_show():
    deck = _deck(
        [C("10S"), C("10H"), C("10D"), C("KC"), C("2C"), C("3C")],
        [C("5S"), C("5H"), C("5D"), C("JS"), C("2D"), C("3D")],
        C("5C"),
    )
    record = play_game(POLICY_AG, POLICY_AG, 1, deck_source=lambda i: deck, start_scores=(0, 119))
    assert record.score[1] == 121
    assert record.deals == 1
    assert record.per_deal[0]["show_order"] == ["pone_hand"]


def test_show_order_is_pone_dealer_crib():
    record = play_game(POLICY_AG, POLICY_AG, 3)
    checked = 0
    for deal in record.per_deal:
        if "show" in deal:
            full = ["pone_hand", "dealer_hand", "crib"]
            # A show that crosses 121 stops immediately, so the recorded order
            # is a prefix of the normative order.
            assert deal["show_order"] == full[: len(deal["show_order"])]
            checked += 1
    assert checked > 0


def test_crib_only_scored_by_dealer():
    record = play_game(POLICY_AG, POLICY_AG, 5)
    for deal in record.per_deal:
        if "show" in deal:
            crib = [s for s in deal["show"] if s["kind"] == "crib"][0]
            assert crib["player"] == deal["dealer"]


def test_total_points_conserved():
    record = play_game(POLICY_AG, POLICY_AG, 7)
    totals = [0, 0]
    for deal in record.per_deal:
        for award in deal["awards"]:
            totals[award["player"]] += award["points"]
    assert tuple(totals) == record.score


def test_starter_never_dealt():
    record = play_game(POLICY_AG, POLICY_AG, 11)
    for deal in record.per_deal:
        assert deal["starter"] not in deal["dealt"][0]
        assert deal["starter"] not in deal["dealt"][1]


def test_mean_deals_between_8_and_10():
    counts = [play_game(POLICY_AG, POLICY_AG, seed).deals for seed in range(200)]
    mean = sum(counts) / len(counts)
    assert 8 <= mean <= 10
