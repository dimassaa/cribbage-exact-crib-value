"""The named policy cells used by the campaign."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Policy:
    """A discard level plus a pegging level and crib model."""

    name: str
    discard: str
    pegging: str
    model: str = "uniform"
    script: str | None = None


POLICY_EX = Policy("EX", "exact", "exact", "uniform")
POLICY_EG = Policy("EG", "exact", "greedy", "uniform")
POLICY_RX = Policy("RX", "rank", "exact", "uniform")
POLICY_RG = Policy("RG", "rank", "greedy", "uniform")
POLICY_AX = Policy("AX", "add", "exact", "uniform")
POLICY_AG = Policy("AG", "add", "greedy", "uniform")
POLICY_HG = Policy("HG", "hand", "greedy", "uniform")
POLICY_PIMC = Policy("PIMC", "add", "pimc", "uniform")
POLICY_PIMC_EX = Policy("PIMC_EX", "add", "pimc", "uniform")
POLICY_AG_SCRIPT = Policy("AG_script", "add", "greedy", "uniform", script="ascending")
POLICY_STAR = Policy("STAR", "star", "greedy", "uniform")

CELLS = {
    "AG": POLICY_AG,
    "AX": POLICY_AX,
    "RG": POLICY_RG,
    "RX": POLICY_RX,
    "EG": POLICY_EG,
    "EX": POLICY_EX,
    "HG": POLICY_HG,
}

# Focal cells evaluated against the fixed AG opponent in seat 1.
FOCAL_ORDER = ("AG", "AX", "RG", "RX", "EG", "EX", "HG")
