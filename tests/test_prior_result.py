"""Prior-result validation and the labelled pegging timing sample."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from verify_prior_result import EXPECTED_VALUE, martin_rounding, martin_value  # noqa: E402

from cribbage.cards import card_id  # noqa: E402
from cribbage.pegging import state_count  # noqa: E402


@pytest.mark.slow
def test_martin_exact():
    value = martin_value()
    assert value == EXPECTED_VALUE
    assert abs(float(value) - 8.293937528046) < 1e-12


def test_martin_rounding():
    assert martin_rounding(EXPECTED_VALUE) == 8.293938


def test_state_count_exhaustive_max_2229():
    hand = [card_id(r, 0) for r in (1, 2, 3, 4)]
    assert state_count([hand, hand]) == 2229


def test_timing_is_labelled_sample_max():
    out = subprocess.check_output(
        [sys.executable, str(ROOT / "scripts" / "measure_pegging.py"), "--sample", "5"],
        cwd=ROOT,
        text=True,
    )
    assert "sample maximum" in out
    assert "not a bound" in out or "not a gate" in out
