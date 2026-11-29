"""Headline regression, figure provenance, explorer self-containment and the
anti-artefact test that can fail on a hidden crib-model dependence."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from PIL import Image

from conftest import ROOT, SMOKE

TOL = 1e-6


def _read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_headline_values_match_summary():
    headline = json.loads((SMOKE / "summaries" / "headline.json").read_text(encoding="utf-8"))
    cells = {r["cell"]: float(r["mean"]) for r in _read(SMOKE / "summaries" / "cells.csv")}
    decomp = {r["component"]: float(r["estimate"]) for r in _read(SMOKE / "summaries" / "decomposition.csv")}
    expected = {
        "T": cells["EX"] - cells["AG"],
        "A": cells["RG"] - cells["AG"],
        "B": cells["EG"] - cells["RG"],
        "C": cells["EX"] - cells["EG"],
        "I": (cells["EX"] - cells["EG"]) - (cells["RX"] - cells["RG"]),
    }
    for name, value in expected.items():
        assert abs(decomp[name] - value) < TOL
        assert abs(float(headline[name]) - value) < TOL
    assert abs(decomp["A"] + decomp["B"] + decomp["C"] - decomp["T"]) < TOL
    share = expected["C"] / expected["T"]
    assert abs(float(headline["share_C"]) - share) < TOL


def test_all_figures_exist_and_are_300dpi():
    figures = sorted((SMOKE / "figures").glob("fig*.png"))
    assert len(figures) == 7
    for path in figures:
        with Image.open(path) as img:
            dpi = img.info.get("dpi", (0, 0))
            assert abs(dpi[0] - 300) < 1.0 and abs(dpi[1] - 300) < 1.0


def test_explorer_is_self_contained():
    path = SMOKE / "reports" / "explorer.html"
    text = path.read_text(encoding="utf-8")
    assert path.stat().st_size < 2_000_000
    assert "http://" not in text and "https://" not in text
    assert "<script src" not in text and "<link " not in text
    assert "model" in text.lower() and "opponent" in text.lower()


def test_headline_not_crib_model_artifact():
    headline = json.loads((SMOKE / "summaries" / "headline.json").read_text(encoding="utf-8"))
    decomp = {r["component"]: float(r["estimate"]) for r in _read(SMOKE / "summaries" / "decomposition.csv")}
    rows = _read(SMOKE / "summaries" / "model_arm.csv")
    manifest = json.loads((SMOKE / "manifest.json").read_text(encoding="utf-8"))
    b0 = decomp["B"]
    dependent = False
    for row in rows:
        b = float(row["B"])
        lo = float(row["delta_B_ci_lo"])
        hi = float(row["delta_B_ci_hi"])
        dependent = dependent or ((b > 0) != (b0 > 0)) or lo < -0.20 or hi > 0.20
        # Both arms of B(m) must use the same model, and the manifest must agree.
        assert row["model_id_exact"] == row["model_id_rank"] == row["model"]
        assert manifest["model_arm_models"][row["model"]]["exact"] == row["model"]
        assert manifest["model_arm_models"][row["model"]]["rank"] == row["model"]
    assert headline["model_dependent"] == dependent
    prose = (ROOT / "README.md").read_text(encoding="utf-8").lower() + (
        ROOT / "ARTICLE.md"
    ).read_text(encoding="utf-8").lower()
    assert "model-robust" not in prose
    if dependent:
        assert "crib-model dependence is bounded at" in prose
        assert str(headline["model_bound"]) in prose or "{{model_bound}}" in prose


def test_no_numeric_headline_literal_in_prose():
    headline = json.loads((SMOKE / "summaries" / "headline.json").read_text(encoding="utf-8"))
    prose = (ROOT / "README.md").read_text(encoding="utf-8") + (
        ROOT / "ARTICLE.md"
    ).read_text(encoding="utf-8")
    for key in ("T", "A", "B", "C", "share_C", "model_bound"):
        value = str(headline.get(key, ""))
        if value:
            assert value not in prose
    assert "{{T}}" in prose
