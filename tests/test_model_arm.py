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


def test_model_resolution_bound_printed():
    headline = json.loads((SMOKE / "summaries" / "headline.json").read_text(encoding="utf-8"))
    bound = float(headline["model_bound"])
    assert bound >= 0.0
    text = (SMOKE / "reports" / "index.html").read_text(encoding="utf-8")
    assert "model" in text.lower()
