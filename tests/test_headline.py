"""Headline regression on the committed full-campaign summaries.

The values below are the final artefacts of the campaign of record.  The
explicit tolerances catch a sign error in the dealer/pone crib convention, a
change to the tie-break, a silent change of crib model, a change in the
pegging sign convention, or an accidental change of n.  The decomposition is
also recomputed from the cell means, so a hand-edited `headline.json` cannot
pass on its own.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

from conftest import FINAL, ROOT
from cribbage.stats import joint_pair_bootstrap, percentile_interval

# Six-decimal storage tolerance for a contrast recomputed from rounded cell
# means; the smallest quoted effect is 0.018, so this cannot hide a real change.
TOL = 2e-6

# Final committed values, read from artifacts/summaries/headline.json.
PINNED = {
    "T": 6.008462,
    "A": -0.032179,
    "B": 0.018462,
    "C": 6.022179,
    "I": -0.010449,
    "A_plus_B": -0.013718,
    "share_C": 1.002283,
    "model_bound": 0.264177,
    "pimc_gap": 2.875500,
    "win_rate_T": 0.913269,
    "margin_T": 24.736026,
    "mde_T": 0.206468,
    "mde_B": 0.071688,
    "mde_C": 0.226625,
    "sigma_T": 9.204728,
    "sigma_B": 2.904253,
    "sigma_C": 9.181072,
    "seat_role_diff": 8.210000,
}
PINNED_CI = {
    "T": (5.866599, 6.151096),
    "A": (-0.081603, 0.020580),
    "B": (-0.027694, 0.063784),
    "C": (5.883200, 6.166667),
    "I": (-0.055518, 0.035260),
    "A_plus_B": (-0.065897, 0.038591),
    "share_C": (0.993589, 1.011053),
    "pimc_gap": (2.450000, 3.316000),
    "win_rate_T": (0.908846, 0.917566),
}
PINNED_CELLS = {
    "AG": 114.124423,
    "AX": 120.132692,
    "RG": 114.092244,
    "RX": 120.124872,
    "EG": 114.110705,
    "EX": 120.132885,
    "HG": 113.060769,
}


def _read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _headline() -> dict:
    return json.loads((FINAL / "summaries" / "headline.json").read_text(encoding="utf-8"))


def test_headline_values_match_summary():
    headline = _headline()
    cells = {r["cell"]: float(r["mean"]) for r in _read(FINAL / "summaries" / "cells.csv")}
    decomp = {
        r["component"]: float(r["estimate"])
        for r in _read(FINAL / "summaries" / "decomposition.csv")
    }

    for cell, value in PINNED_CELLS.items():
        assert abs(cells[cell] - value) < TOL, cell

    expected = {
        "T": cells["EX"] - cells["AG"],
        "A": cells["RG"] - cells["AG"],
        "B": cells["EG"] - cells["RG"],
        "C": cells["EX"] - cells["EG"],
        "I": (cells["EX"] - cells["EG"]) - (cells["RX"] - cells["RG"]),
    }
    for name, value in expected.items():
        assert abs(decomp[name] - value) < TOL, name
        assert abs(float(headline[name]) - value) < TOL, name
        assert abs(float(headline[name]) - PINNED[name]) < 1e-6, name
        assert abs(decomp[name] - PINNED[name]) < 1e-6, name

    assert abs(decomp["A"] + decomp["B"] + decomp["C"] - decomp["T"]) < TOL
    assert abs(float(headline["A_plus_B"]) - (PINNED["A"] + PINNED["B"])) <= 1.5e-6
    assert abs(decomp["A+B"] - float(headline["A_plus_B"])) < TOL
    assert abs(float(headline["share_C"]) - expected["C"] / expected["T"]) < TOL

    for name, value in PINNED.items():
        if name in ("T", "A", "B", "C", "I", "share_C"):
            continue
        assert abs(float(headline[name]) - value) < 1e-6, name

    assert int(headline["n_pairs"]) == 15_600
    assert int(headline["n_games"]) == 109_200
    assert int(headline["master_seed"]) == 20_261_129
    assert headline["mode"] == "full"


def test_headline_intervals_contain_estimates():
    headline = _headline()
    for name, (lo, hi) in PINNED_CI.items():
        assert abs(float(headline[f"{name}_ci_lo"]) - lo) < 1e-6, name
        assert abs(float(headline[f"{name}_ci_hi"]) - hi) < 1e-6, name
        assert lo <= float(headline[name]) <= hi, name
    # The family-P decision intervals are wider than the raw 95% intervals.
    rows = {r["comparison"]: r for r in _read(FINAL / "summaries" / "comparisons.csv")}
    for name in ("B", "C"):
        raw = float(rows[name]["ci_hi"]) - float(rows[name]["ci_lo"])
        adj = float(rows[name]["adjusted_hi"]) - float(rows[name]["adjusted_lo"])
        assert adj > raw, name


def test_a_plus_b_interval_recomputes_from_committed_pairs():
    """The headline interval must be reproducible without the gitignored log."""
    headline = _headline()
    rows = _read(FINAL / "summaries" / "a_plus_b_pairs.csv")
    values = np.array([float(r["EG_minus_AG"]) for r in rows], dtype=np.float64)
    assert len(values) == int(headline["n_pairs"]) == 15_600
    assert abs(values.mean() - float(headline["A_plus_B"])) < 1e-6
    boot = joint_pair_bootstrap(
        {"ab": values},
        n_boot=int(headline["A_plus_B_n_boot"]),
        seed=int(headline["A_plus_B_seed"]),
    )["boot"]["ab"]
    lo, hi = percentile_interval(boot)
    assert abs(lo - float(headline["A_plus_B_ci_lo"])) < 1e-6
    assert abs(hi - float(headline["A_plus_B_ci_hi"])) < 1e-6
    assert float(headline["A_plus_B_ci_lo"]) <= float(headline["A_plus_B"]) <= float(
        headline["A_plus_B_ci_hi"]
    )


def test_pimc_and_model_arm_reconcile():
    headline = _headline()
    pimc = _read(FINAL / "summaries" / "pimc.csv")
    assert len(pimc) == 2
    assert abs(sum(float(r["gap"]) for r in pimc) / 2 - PINNED["pimc_gap"]) < 1e-6
    assert {int(r["replicate"]) for r in pimc} == {1, 2}
    assert all(float(r["ci_lo"]) <= float(r["gap"]) <= float(r["ci_hi"]) for r in pimc)

    model = _read(FINAL / "summaries" / "model_arm.csv")
    bound = max(
        max(abs(float(r["delta_B_ci_lo"])), abs(float(r["delta_B_ci_hi"]))) for r in model
    )
    assert abs(bound - PINNED["model_bound"]) < 1e-6
    # The B-only bound and the discard-null (A+B) bound are separate quantities;
    # the prose must not apply the former to the latter.
    null_bound = max(
        max(abs(float(r["delta_discard_ci_lo"])), abs(float(r["delta_discard_ci_hi"])))
        for r in model
    )
    assert abs(null_bound - float(headline["discard_null_bound"])) < 1e-6
    resolution = max(float(r["resolution"]) for r in model)
    assert abs(resolution - float(headline["model_resolution"])) < 1e-6
    assert 0.0 < resolution < 1.0
    manifest = json.loads((FINAL / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["model_tables"]["mu1"]["M"] == 20_000
    assert manifest["model_tables"]["mu2"]["M"] == 20_000


def test_all_figures_exist_and_are_300dpi():
    figures = sorted((FINAL / "figures").glob("fig*.png"))
    assert len(figures) == 7
    for path in figures:
        with Image.open(path) as img:
            dpi = img.info.get("dpi", (0, 0))
            assert abs(dpi[0] - 300) < 1.0 and abs(dpi[1] - 300) < 1.0, path.name


def test_explorer_is_self_contained():
    path = FINAL / "reports" / "explorer.html"
    text = path.read_text(encoding="utf-8")
    assert path.stat().st_size < 2_000_000
    assert "http://" not in text and "https://" not in text
    assert "<script src" not in text and "<link " not in text
    assert "model" in text.lower() and "opponent" in text.lower()


def test_headline_not_crib_model_artifact():
    headline = _headline()
    decomp = {
        r["component"]: float(r["estimate"])
        for r in _read(FINAL / "summaries" / "decomposition.csv")
    }
    rows = _read(FINAL / "summaries" / "model_arm.csv")
    manifest = json.loads((FINAL / "manifest.json").read_text(encoding="utf-8"))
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
        assert str(headline["model_bound"]) in prose
