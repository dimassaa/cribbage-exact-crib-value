"""Card encoding for two-player six-card cribbage.

A card id is ``4 * (rank - 1) + suit`` with ranks A=1 .. K=13 and suits
0..3.  This ordering is also the lexicographic (rank, suit) order used for
the fixed tie-break in the discard policies.
"""

from __future__ import annotations

import numpy as np

RANK_NAMES = ("", "A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUIT_NAMES = ("C", "D", "H", "S")

# Per-card lookup tables.  The arrays are immutable by convention: every
# consumer treats them as constants, which makes vectorised table builds cheap.
RANK = np.array([(card // 4) + 1 for card in range(52)], dtype=np.int8)
SUIT = np.array([card % 4 for card in range(52)], dtype=np.int8)
VAL = np.minimum(RANK, 10).astype(np.int8)


def card_id(rank: int, suit: int) -> int:
    """Return the dense card id for ``rank`` (1..13) and ``suit`` (0..3)."""
    if not (1 <= rank <= 13) or not (0 <= suit <= 4):
        raise ValueError(f"invalid card rank/suit: {rank}/{suit}")
    return 4 * (rank - 1) + suit


def rank_of(card: int) -> int:
    """Rank (1..13) of a dense card id."""
    return (card // 4) + 1


def suit_of(card: int) -> int:
    """Suit (0..3) of a dense card id."""
    return card % 4


def value_of(card: int) -> int:
    """Cribbage count value: face cards count ten, aces one."""
    return min(rank_of(card), 10)


def full_deck() -> list[int]:
    """The canonical 52-card deck in dense-id order."""
    return list(range(52))


def card_name(card: int) -> str:
    """Human-readable card name, e.g. ``5H``; used in reports and tests."""
    return f"{RANK_NAMES[rank_of(card)]}{SUIT_NAMES[suit_of(card)]}"
