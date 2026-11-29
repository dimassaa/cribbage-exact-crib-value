"""Publication-grade static figures, generated only from committed summaries."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .cards import RANK_NAMES, card_id, rank_of
from .keep_table import keep_table
from .scoring import score5

OKABE_ITO = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"]


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=9)
    ax.grid(False)


def _save(fig, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=300, bbox_inches="tight", metadata={"Software": "cribbage-exact-crib-value"})


def fig01_total_gap(summaries: Path, out: Path):
    rows = {r["component"]: r for r in _read_csv(summaries / "decomposition.csv")}
    if "T" not in rows:
        return
    r = rows["T"]
    est = float(r["estimate"])
    lo, hi = float(r["ci_lo"]), float(r["ci_hi"])
    fig, ax = plt.subplots(figsize=(5.2, 2.6))
    ax.errorbar([0], [est], yerr=[[est - lo], [hi - est]], fmt="o", color=OKABE_ITO[0], capsize=6)
    ax.axhline(0, color="#555555", lw=0.8)
    ax.set_xlim(-0.6, 0.6)
    ax.set_xticks([0])
    ax.set_xticklabels(["EX − AG"])
    ax.set_ylabel("points per game (95% CI)")
    ax.set_title("Total gap over the human baseline", fontsize=10)
    _style(ax)
    _save(fig, out / "fig01_total_gap.png")
    plt.close(fig)


def fig02_decomposition(summaries: Path, out: Path):
    rows = {r["component"]: r for r in _read_csv(summaries / "decomposition.csv")}
    if not {"A", "B", "C"} <= set(rows):
        return
    names = ["A", "B", "C"]
    labels = ["table/model", "hand conditioning", "pegging"]
    vals = [float(rows[n]["estimate"]) for n in names]
    los = [float(rows[n]["ci_lo"]) for n in names]
    his = [float(rows[n]["ci_hi"]) for n in names]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    positions = list(range(len(names)))
    for i, (name, label, val, lo, hi) in enumerate(zip(names, labels, vals, los, his)):
        color = OKABE_ITO[i]
        ax.bar(positions[i], val, color=color, width=0.6, label=f"{name}: {label}")
        ax.errorbar(
            positions[i],
            val,
            yerr=[[max(0.0, val - lo)], [max(0.0, hi - val)]],
            fmt="none",
            ecolor="#222222",
            capsize=5,
        )
    ax.axhline(0, color="#555555", lw=0.8)
    ax.set_xticks(positions)
    ax.set_xticklabels([f"{n}\n{l}" for n, l in zip(names, labels)])
    ax.set_ylabel("points per game (95% CI)")
    ax.set_title("Decomposition T = A + B + C", fontsize=10)
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    _style(ax)
    _save(fig, out / "fig02_decomposition.png")
    plt.close(fig)


def fig03_loss_distribution(summaries: Path, out: Path):
    rows = _read_csv(summaries / "discard_loss.csv")
    if not rows:
        return
    fig, ax = plt.subplots(figsize=(5.4, 3.0))
    levels = ["hand", "add", "rank", "exact"]
    for i, level in enumerate(levels):
        vals = np.sort(np.array([float(r["loss"]) for r in rows if r["level"] == level]))
        if len(vals) == 0:
            continue
        y = np.arange(1, len(vals) + 1) / len(vals)
        ax.step(vals, y, where="post", label=level, color=OKABE_ITO[i], lw=1.4)
    ax.set_xlabel("per-deal discard loss (points)")
    ax.set_ylabel("ECDF")
    ax.set_title("How often each level is exactly right", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    _style(ax)
    _save(fig, out / "fig03_loss_distribution.png")
    plt.close(fig)


def fig04_keep_ev_surface(summaries: Path, out: Path):
    T = keep_table()
    total = np.zeros((14, 14))
    count = np.zeros((14, 14))
    from itertools import combinations

    for keep in combinations(range(52), 4):
        ranks = sorted(rank_of(c) for c in keep)
        a, b = ranks[0], ranks[1]
        # Pooled over hands containing K, the starter is uniform over 48 cards.
        from .keep_table import colex_index

        total[a, b] += float(T[colex_index(keep)]) / 48.0
        count[a, b] += 1
    surface = np.divide(total, count, out=np.zeros_like(total), where=count > 0)[1:14, 1:14]
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    im = ax.imshow(surface, origin="lower", cmap="cividis", aspect="equal")
    ax.set_xticks(range(13))
    ax.set_yticks(range(13))
    ax.set_xticklabels([RANK_NAMES[r] for r in range(1, 14)], fontsize=8)
    ax.set_yticklabels([RANK_NAMES[r] for r in range(1, 14)], fontsize=8)
    ax.set_xlabel("second-lowest keep rank")
    ax.set_ylabel("lowest keep rank")
    ax.set_title("Mean keep hand EV U(H,K)", fontsize=10)
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("points per hand", fontsize=8)
    _save(fig, out / "fig04_keep_ev_surface.png")
    plt.close(fig)


def fig05_crib_model(summaries: Path, out: Path):
    rows = _read_csv(summaries / "model_arm.csv")
    if not rows:
        return
    fig, ax = plt.subplots(figsize=(5.6, 2.8))
    for i, r in enumerate(rows):
        y = i
        b = float(r["B"])
        lo, hi = float(r["B_ci_lo"]), float(r["B_ci_hi"])
        ax.errorbar([b], [y], xerr=[[b - lo], [hi - b]], fmt="o", color=OKABE_ITO[i + 1], capsize=5)
        ax.text(hi + 0.03, y, f"{r['model']}", va="center", fontsize=8)
    ax.axvline(0, color="#555555", lw=0.8)
    ax.set_yticks([])
    ax.set_xlabel("hand-conditioning component B(m) (points per game, 95% CI)")
    ax.set_title("Crib-model dependence of B", fontsize=10)
    _style(ax)
    _save(fig, out / "fig05_crib_model.png")
    plt.close(fig)


def fig06_pegging(summaries: Path, out: Path):
    cells = {r["cell"]: r for r in _read_csv(summaries / "cells.csv")}
    if not cells:
        return
    fig, ax = plt.subplots(figsize=(5.4, 2.8))
    labels = []
    vals = []
    for i, cell in enumerate(["AG", "EG", "EX"]):
        if cell not in cells:
            continue
        labels.append(cell)
        vals.append(float(cells[cell]["pegging_points_per_deal"]))
        ax.bar(i, vals[-1], color=OKABE_ITO[i], width=0.55)
    pimc = _read_csv(summaries / "pimc.csv")
    title = "Pegging points per deal"
    if pimc:
        title += f"; PIMC gap {float(pimc[0]['gap']):.2f}"
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels)
    ax.set_ylabel("points per deal")
    ax.set_title(title, fontsize=10)
    _style(ax)
    _save(fig, out / "fig06_pegging.png")
    plt.close(fig)


def fig07_explorer_fallback(summaries: Path, out: Path):
    # One documented hand, with the model id and sigma printed in the caption.
    hand = [card_id(5, 0), card_id(5, 1), card_id(5, 2), card_id(11, 3), card_id(13, 0), card_id(12, 1)]
    from .discard import choose_discard, discard_objective

    rows = []
    for keep in __import__("itertools").combinations(sorted(hand), 4):
        discard = tuple(c for c in hand if c not in keep)
        value = discard_objective(hand, discard, True, "exact", "uniform")
        rows.append((discard, keep, value))
    rows.sort(key=lambda x: x[2], reverse=True)
    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    ax.axis("off")
    cell_text = [
        [f"{rank_of(d[0])}-{rank_of(d[1])}", f"{len([c for c in k])}", f"{v:.3f}"]
        for d, k, v in rows[:15]
    ]
    table = ax.table(
        cellText=cell_text,
        colLabels=["discard ranks", "keep size", "objective"],
        loc="center",
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 1.35)
    ax.set_title("Explorer fallback: model μ0, dealer (σ=+1)", fontsize=10)
    _save(fig, out / "fig07_explorer_fallback.png")
    plt.close(fig)


def make_all_figures(summaries: Path, outdir: Path) -> list[Path]:
    summaries = Path(summaries)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    fig01_total_gap(summaries, outdir)
    fig02_decomposition(summaries, outdir)
    fig03_loss_distribution(summaries, outdir)
    fig04_keep_ev_surface(summaries, outdir)
    fig05_crib_model(summaries, outdir)
    fig06_pegging(summaries, outdir)
    fig07_explorer_fallback(summaries, outdir)
    return sorted(outdir.glob("fig*.png"))
