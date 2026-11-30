"""Test helpers: card strings and artifact paths."""

from __future__ import annotations

from pathlib import Path

from cribbage.cards import card_id

ROOT = Path(__file__).resolve().parents[1]
SMOKE = ROOT / "artifacts" / "smoke"
FINAL = ROOT / "artifacts"


def C(text: str) -> int:
    """Parse ``5H``/``10S``/``AS`` into a dense card id."""
    rank_text = text[:-1]
    suit_text = text[-1]
    ranks = {"A": 1, "J": 11, "Q": 12, "K": 13}
    rank = ranks.get(rank_text, None)
    if rank is None:
        rank = int(rank_text)
    suit = "CDHS".index(suit_text)
    return card_id(rank, suit)
