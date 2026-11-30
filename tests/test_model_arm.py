"""Model-matched arm and the printed resolution bound."""

from __future__ import annotations

import csv
import json

from conftest import SMOKE


def test_model_arm_uses_same_model_in_both_arms():
    with open(SMOKE / "summaries" / "model_arm.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert {r["model"] for r in rows} == {"mu1", "mu2"}
    for row in rows:
        assert row["model_id_exact"] == row["model_id_rank"] == row["model"]
        assert float(row["B_ci_lo"]) <= float(row["B"]) <= float(row["B_ci_hi"])
        assert float(row["delta_discard_ci_lo"]) <= float(row["delta_discard"])
        assert float(row["delta_discard"]) <= float(row["delta_discard_ci_hi"])
        assert float(row["resolution"]) > 0.0


def test_model_resolution_bound_printed():
    headline = json.loads((SMOKE / "summaries" / "headline.json").read_text(encoding="utf-8"))
    bound = float(headline["model_bound"])
    resolution = float(headline["model_resolution"])
    assert bound >= 0.0
    # The smoke arm has only 40 pairs, so its resolution is coarse; the full
    # campaign's resolution is bounded and pinned in test_headline.py.
    assert 0.0 < resolution < 20.0
    text = (SMOKE / "reports" / "index.html").read_text(encoding="utf-8")
    assert "model" in text.lower()
    # The report must print the bound and the arm's actual resolution, not a
    # generic model sentence.
    assert headline["model_bound"] in text
    assert headline["discard_null_bound"] in text
    assert headline["model_resolution"] in text
    assert "resolution" in text.lower()
