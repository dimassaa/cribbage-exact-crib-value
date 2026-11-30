"""Campaign driver: paired deals, fixed-index reduction, summaries and manifest.

Every cell in a pair sees the same shuffled deck sequence.  Workers return
results keyed by pair index; the main process writes them into a preallocated
array slot, so every mean and bootstrap runs in pair-id order regardless of
worker count.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import multiprocessing as mp
import os
import platform
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np

from .cards import rank_of
from .crib import (
    PAIR_TRIPLE_SCORE,
    model_table,
    model_table_metadata,
    pair_index,
    rank_table_from_model,
)
from .discard import choose_discard, discard_objective
from .figures import make_all_figures
from .game import play_game
from .keep_table import keep_table, table_digest
from .pegging import pegging_state_stats
from .policies import CELLS, FOCAL_ORDER, POLICY_AG, POLICY_AX, POLICY_EX, POLICY_PIMC, Policy
from .scoring import PUBLISHED_HISTOGRAM, full_histogram, rank_table
from .stats import (
    Z_9875,
    bootstrap_ratio,
    cluster_bootstrap_rate,
    effect_dz,
    joint_pair_bootstrap,
    normal_interval,
    percentile_interval,
    wilson,
)

# z for 80% power; paired with Z_9875 it gives the family-P MDE used for B.
Z_POWER_80 = 0.8416212335729143

ROOT = Path(__file__).resolve().parents[2]
MASTER_SEED = 20261129
SMOKE_SEED = 20261130
MAX_DECKS = 80  # more than any game to 121 observed; streams are deterministic

MODES = {
    "smoke": {
        "n_pairs": 150,
        "seed": SMOKE_SEED,
        "pimc_pairs": 40,
        "model_pairs": 40,
        "seat_pairs": 40,
        "n_boot": 2000,
        "census_hands": 40,
        "census_m": 20,
        "pimc_m": 4,
        "model_m": 20,
        "state_deals": 24,
    },
    "full": {
        "n_pairs": 15600,
        "seed": MASTER_SEED,
        "pimc_pairs": 1000,
        "model_pairs": 2400,
        "seat_pairs": 2400,
        "n_boot": 10000,
        "census_hands": 1000,
        "census_m": 200,
        "pimc_m": 32,
        "model_m": 200,
        "state_deals": 400,
    },
    "sizing": {
        "n_pairs": 600,
        "seed": 20261131,
        "pimc_pairs": 0,
        "model_pairs": 0,
        "seat_pairs": 0,
        "n_boot": 1000,
        "census_hands": 0,
        "census_m": 40,
        "pimc_m": 4,
        "model_m": 20,
        "state_deals": 0,
    },
    "determinism": {
        "n_pairs": 300,
        "seed": 20261132,
        "pimc_pairs": 0,
        "model_pairs": 0,
        "seat_pairs": 0,
        "n_boot": 200,
        "census_hands": 0,
        "census_m": 20,
        "pimc_m": 4,
        "model_m": 20,
        "state_deals": 0,
    },
}


def pimc_noise_rule(gap1: float, gap2: float, halfwidth: float) -> bool:
    """True when the two PIMC replicates differ by more than half a CI width."""
    return abs(gap1 - gap2) > 0.5 * halfwidth


def seed_for(master_seed: int, experiment_id: int, pair: int, cell: int = 0) -> int:
    """Deterministic 63-bit stream seed for one unit."""
    ss = np.random.SeedSequence(master_seed, spawn_key=(experiment_id, pair, cell))
    return int(ss.generate_state(1, dtype=np.uint32)[0])


def _decks_for_pair(master_seed: int, pair: int, n_decks: int = MAX_DECKS) -> list[list[int]]:
    rng = np.random.default_rng(seed_for(master_seed, 0, pair, 0))
    return [rng.permutation(52).tolist() for _ in range(n_decks)]


def _pair_job(args):
    pair, master_seed, cells = args
    decks = _decks_for_pair(master_seed, pair)
    scores: dict[str, int] = {}
    opponent: dict[str, int] = {}
    deals: dict[str, int] = {}
    pegging: dict[str, int] = {}
    for ci, cell in enumerate(cells):
        policy = CELLS[cell]
        cell_seed = seed_for(master_seed, 1, pair, ci + 1)
        record = play_game(
            policy,
            POLICY_AG,
            cell_seed,
            deck_source=lambda i: decks[i],
        )
        scores[cell] = record.score[0]
        opponent[cell] = record.score[1]
        deals[cell] = record.deals
        pegging[cell] = sum(sum(d.get("pegging_points", [0, 0])) for d in record.per_deal)
    return {
        "pair": pair,
        "scores": scores,
        "opponent": opponent,
        "deals": deals,
        "pegging": pegging,
    }


def _model_job(args):
    pair, master_seed, m = args
    decks = _decks_for_pair(master_seed, pair)
    out: dict[str, int] = {}
    for mi, model in enumerate(("mu1", "mu2")):
        for li, level in enumerate(("exact", "rank")):
            policy = Policy(f"{level}_{model}", level, "greedy", model)
            seed = seed_for(master_seed, 3, pair, mi * 2 + li + 1)
            record = play_game(
                policy, POLICY_AG, seed, deck_source=lambda i: decks[i], discard_m=m
            )
            out[f"{level}_{model}"] = record.score[0]
    return {"pair": pair, "scores": out}


def _pimc_job(args):
    pair, master_seed, m = args
    decks = _decks_for_pair(master_seed, pair)
    ax = play_game(
        POLICY_AX,
        POLICY_AG,
        seed_for(master_seed, 2, pair, 1),
        deck_source=lambda i: decks[i],
    )
    p1 = play_game(
        POLICY_PIMC,
        POLICY_AG,
        seed_for(master_seed, 2, pair, 2),
        deck_source=lambda i: decks[i],
        pimc_m=m,
    )
    p2 = play_game(
        POLICY_PIMC,
        POLICY_AG,
        seed_for(master_seed, 2, pair, 3),
        deck_source=lambda i: decks[i],
        pimc_m=m,
    )
    acc1 = float(np.mean([d.get("pegging_acceptance", 1.0) for d in p1.per_deal]))
    acc2 = float(np.mean([d.get("pegging_acceptance", 1.0) for d in p2.per_deal]))
    return {
        "pair": pair,
        "ax": ax.score[0],
        "pimc1": p1.score[0],
        "pimc2": p2.score[0],
        "accept1": acc1,
        "accept2": acc2,
    }


def _seat_job(args):
    pair, master_seed = args
    decks = _decks_for_pair(master_seed, pair)
    ex = play_game(
        POLICY_AG,
        POLICY_EX,
        seed_for(master_seed, 4, pair, 1),
        deck_source=lambda i: decks[i],
    )
    ag = play_game(
        POLICY_AG,
        POLICY_AG,
        seed_for(master_seed, 4, pair, 2),
        deck_source=lambda i: decks[i],
    )
    return {"pair": pair, "ex_seat1": ex.score[1], "ag_seat1": ag.score[1]}


def _run_jobs(job, args_list, workers: int):
    if workers <= 1:
        return [job(a) for a in args_list]
    # Spawn avoids the fork-after-matplotlib warning and the deadlock risk it
    # signals; the jobs and their args are top-level and picklable.
    with mp.get_context("spawn").Pool(processes=workers) as pool:
        return pool.map(job, args_list, chunksize=max(1, len(args_list) // (workers * 8)))


def _census(master_seed: int, n_hands: int, m: int) -> list[dict]:
    rng = np.random.default_rng(seed_for(master_seed, 5, 0, 0))
    rows: list[dict] = []
    for hand_id in range(n_hands):
        hand = sorted(int(c) for c in rng.choice(52, size=6, replace=False))
        is_dealer = hand_id % 2 == 0
        primary = choose_discard(hand, is_dealer, "exact", "uniform")
        primary_pair = primary[0]
        for model in ("mu0", "mu1", "mu2"):
            mc = model if model != "mu0" else "uniform"
            best = choose_discard(hand, is_dealer, "exact", mc, m=m)
            value_primary = discard_objective(
                hand,
                primary_pair,
                is_dealer,
                "exact",
                mc,
                m=m,
            )
            loss = max(0.0, best[2] - value_primary)
            rows.append(
                {
                    "hand_id": hand_id,
                    "model": model,
                    "chosen_pair": primary_pair if model == "mu0" else best[0],
                    "ev": best[2],
                    "agreement": int((primary_pair if model == "mu0" else best[0]) == primary_pair),
                    "loss_vs_primary": loss,
                    "loss_per_game": loss * 8.93,
                }
            )
    return rows


def _loss_rows(master_seed: int, n_hands: int) -> list[dict]:
    """Per-deal discard loss of each level against the exact objective."""
    rng = np.random.default_rng(seed_for(master_seed, 7, 0, 0))
    rows: list[dict] = []
    for hand_id in range(n_hands):
        hand = sorted(int(c) for c in rng.choice(52, size=6, replace=False))
        is_dealer = hand_id % 2 == 0
        exact = choose_discard(hand, is_dealer, "exact", "uniform")
        best_value = exact[2]
        for level in ("hand", "add", "rank", "exact"):
            chosen = choose_discard(hand, is_dealer, level, "uniform")
            value = discard_objective(hand, chosen[0], is_dealer, "exact", "uniform")
            rows.append(
                {
                    "level": level,
                    "hand_id": hand_id,
                    "loss": max(0.0, best_value - value),
                }
            )
    return rows


def _state_rows(master_seed: int, n_deals: int) -> list[dict]:
    """Deterministic pegging state counts for a labelled deal sample.

    Wall-clock time deliberately stays out of the committed summary: the
    determinism contract is byte-identical summaries, and a ``ms`` column makes
    that false on every rerun.  The stage wall time is in the manifest.
    """
    rng = np.random.default_rng(seed_for(master_seed, 6, 0, 0))
    rows: list[dict] = []
    for deal_id in range(n_deals):
        deck = rng.permutation(52)
        hands = [deck[0:4], deck[4:8]]
        stats = pegging_state_stats(hands)
        rows.append(
            {
                "deal_id": deal_id,
                "states": stats["states"],
                "memo_entries": stats["memo_entries"],
            }
        )
    return rows


def _fmt(value: float) -> str:
    if value is None or not np.isfinite(value):
        return ""
    return f"{value:.6f}"


def _write_csv(path: Path, header: Sequence[str], rows: Iterable[Sequence]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow(row)


def _bootstrap_contrasts(cells: dict[str, np.ndarray], n_boot: int, seed: int) -> dict:
    res = joint_pair_bootstrap(cells, n_boot=n_boot, seed=seed)
    boot = res["boot"]
    means = res["means"]
    contrasts = {
        "T": cells["EX"] - cells["AG"],
        "A": cells["RG"] - cells["AG"],
        "B": cells["EG"] - cells["RG"],
        "C": cells["EX"] - cells["EG"],
        "I": (cells["EX"] - cells["EG"]) - (cells["RX"] - cells["RG"]),
    }
    boot_c = {
        "T": boot["EX"] - boot["AG"],
        "A": boot["RG"] - boot["AG"],
        "B": boot["EG"] - boot["RG"],
        "C": boot["EX"] - boot["EG"],
        "I": (boot["EX"] - boot["EG"]) - (boot["RX"] - boot["RG"]),
    }
    return {"bootstrap": res, "contrasts": contrasts, "boot": boot_c, "means": means}


def _ci(boot: np.ndarray, alpha: float = 0.05) -> tuple[float, float]:
    return percentile_interval(boot, alpha=alpha)


def _bootstrap_mean_intervals(
    arrays: dict[str, np.ndarray], n_boot: int, seed: int
) -> dict[str, tuple[float, float]]:
    """Paired percentile intervals for the mean of each per-pair array.

    The auxiliary arms (PIMC, model, seat) are bootstrapped over their own pair
    indices.  Applying ``percentile_interval`` to the raw per-pair values would
    instead report the spread between pairs, not the uncertainty of the mean;
    at n = 2,400 that inflated the reported half-width by a factor of ~sqrt(n).
    """
    boot = joint_pair_bootstrap(arrays, n_boot=n_boot, seed=seed)["boot"]
    return {name: percentile_interval(values) for name, values in boot.items()}


def run_campaign(
    mode: str = "smoke",
    workers: int = 1,
    *,
    n_pairs: int | None = None,
    seed: int | None = None,
    outdir: str | Path | None = None,
    cells: Sequence[str] | None = None,
    state_deals: int | None = None,
) -> dict:
    """Run one campaign mode and write the full summary/figure/report chain."""
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}")
    cfg = dict(MODES[mode])
    if n_pairs is not None:
        cfg["n_pairs"] = int(n_pairs)
    if seed is not None:
        cfg["seed"] = int(seed)
    if state_deals is not None:
        cfg["state_deals"] = int(state_deals)
    if cells is None:
        cells = FOCAL_ORDER if mode != "determinism" else ("AG", "EG")
    cells = tuple(cells)
    master_seed = int(cfg["seed"])
    n = int(cfg["n_pairs"])
    if outdir is None:
        outdir = ROOT / ("artifacts/smoke" if mode == "smoke" else "artifacts")
    outdir = Path(outdir)
    summaries = outdir / "summaries"
    figures = outdir / "figures"
    reports = outdir / "reports"
    summaries.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)

    timings: dict[str, float] = {}
    started_all = time.perf_counter()

    def mark(name: str, stage_started: float) -> None:
        """Record and immediately print one stage wall time."""
        elapsed = time.perf_counter() - stage_started
        timings[name] = elapsed
        print(
            f"[{mode}] {name}: {elapsed:.1f}s "
            f"(elapsed {time.perf_counter() - started_all:.1f}s)",
            flush=True,
        )

    # Tables are rebuilt every run, never trusted as opaque binaries.
    t0 = time.perf_counter()
    T = keep_table()
    RT = rank_table()
    mark("tables", t0)

    t0 = time.perf_counter()
    args = [(pair, master_seed, cells) for pair in range(n)]
    pair_results = _run_jobs(_pair_job, args, workers)
    mark("main_campaign", t0)

    cell_arrays = {cell: np.empty(n, dtype=np.float64) for cell in cells}
    opp_arrays = {cell: np.empty(n, dtype=np.float64) for cell in cells}
    deal_arrays = {cell: np.empty(n, dtype=np.int32) for cell in cells}
    peg_arrays = {cell: np.empty(n, dtype=np.float64) for cell in cells}
    for item in pair_results:
        idx = int(item["pair"])
        for cell in cells:
            cell_arrays[cell][idx] = item["scores"][cell]
            opp_arrays[cell][idx] = item["opponent"][cell]
            deal_arrays[cell][idx] = item["deals"][cell]
            peg_arrays[cell][idx] = item["pegging"][cell]

    # The decomposition needs all five component cells.
    needed = {"AG", "RG", "RX", "EG", "EX"}
    t0 = time.perf_counter()
    if not needed <= set(cells):
        # Determinism/sizing callers may pass a subset; still emit a reduced
        # summary set without inventing missing cells.
        pass
    else:
        contrasts = _bootstrap_contrasts(cell_arrays, cfg["n_boot"], master_seed)
    mark("statistics", t0)

    pimc_rows: list[dict] = []
    pimc_pairs = min(int(cfg["pimc_pairs"]), n)
    t0 = time.perf_counter()
    if pimc_pairs:
        pimc_results = _run_jobs(
            _pimc_job,
            [(pair, master_seed, int(cfg["pimc_m"])) for pair in range(pimc_pairs)],
            workers,
        )
        mark("pimc_arm", t0)
        ax = np.array([r["ax"] for r in pimc_results], dtype=float)
        p1 = np.array([r["pimc1"] for r in pimc_results], dtype=float)
        p2 = np.array([r["pimc2"] for r in pimc_results], dtype=float)
        for rep, arr, acc in (
            (1, ax - p1, np.mean([r["accept1"] for r in pimc_results])),
            (2, ax - p2, np.mean([r["accept2"] for r in pimc_results])),
        ):
            lo, hi = _bootstrap_mean_intervals(
                {"gap": arr}, cfg["n_boot"], seed_for(master_seed, 10, rep, 0)
            )["gap"]
            pimc_rows.append(
                {
                    "replicate": rep,
                    "gap": float(arr.mean()),
                    "ci_lo": lo,
                    "ci_hi": hi,
                    "M": int(cfg["pimc_m"]),
                    "acceptance_rate": float(acc),
                }
            )

    model_arm: dict[str, dict] = {}
    model_pairs = min(int(cfg["model_pairs"]), n)
    t0 = time.perf_counter()
    if model_pairs and "AG" in cell_arrays:
        model_results = _run_jobs(
            _model_job,
            [(pair, master_seed, int(cfg["model_m"])) for pair in range(model_pairs)],
            workers,
        )
        mark("model_arm", t0)
        ag_base = cell_arrays["AG"][:model_pairs]
        for mi, model in enumerate(("mu1", "mu2")):
            eg = np.empty(model_pairs)
            rg = np.empty(model_pairs)
            for r in model_results:
                idx = int(r["pair"])
                eg[idx] = r["scores"][f"exact_{model}"]
                rg[idx] = r["scores"][f"rank_{model}"]
            b = eg - rg
            gain = eg - ag_base
            if "contrasts" in locals():
                b0 = contrasts["contrasts"]["B"][:model_pairs]
                # The primary discard null is A+B = EG(mu0) - AG per pair.
                ab0 = (cell_arrays["EG"] - cell_arrays["AG"])[:model_pairs]
            else:
                b0 = np.zeros(model_pairs)
                ab0 = np.zeros(model_pairs)
            delta = b - b0
            # A(m)+B(m) is EG(m)-AG; its change measures how the discard null
            # itself moves, not just the hand-conditioning term B.
            delta_discard = gain - ab0
            intervals = _bootstrap_mean_intervals(
                {
                    "B": b,
                    "discard_gain": gain,
                    "delta_B": delta,
                    "delta_discard": delta_discard,
                },
                cfg["n_boot"],
                seed_for(master_seed, 8, mi, 0),
            )
            lo, hi = intervals["delta_B"]
            dlo, dhi = intervals["delta_discard"]
            # The arm's realised 80%-power MDE from the paired delta_B SD; the
            # old 0.63 used the T planning SD 10 and overstated the arm's
            # resolution.  Family-P z matches the B decision interval.
            sd_delta = float(delta.std(ddof=1)) if model_pairs > 1 else 0.0
            model_arm[model] = {
                "B": float(b.mean()),
                "B_ci_lo": intervals["B"][0],
                "B_ci_hi": intervals["B"][1],
                "discard_gain": float(gain.mean()),
                "discard_gain_ci_lo": intervals["discard_gain"][0],
                "discard_gain_ci_hi": intervals["discard_gain"][1],
                "delta_B": float(delta.mean()),
                "delta_B_ci_lo": lo,
                "delta_B_ci_hi": hi,
                "delta_discard": float(delta_discard.mean()),
                "delta_discard_ci_lo": dlo,
                "delta_discard_ci_hi": dhi,
                "sd_delta_B": sd_delta,
                "resolution": (Z_9875 + Z_POWER_80) * sd_delta / math.sqrt(model_pairs),
            }

    seat_rows: list[dict] = []
    seat_pairs = min(int(cfg["seat_pairs"]), n)
    t0 = time.perf_counter()
    if seat_pairs:
        seat_results = _run_jobs(
            _seat_job, [(pair, master_seed) for pair in range(seat_pairs)], workers
        )
        mark("seat_arm", t0)
        diff = np.array([r["ex_seat1"] - r["ag_seat1"] for r in seat_results])
        lo, hi = _bootstrap_mean_intervals(
            {"diff": diff}, cfg["n_boot"], seed_for(master_seed, 9, 0, 0)
        )["diff"]
        seat_rows.append(
            {
                "role": "focal_seat1",
                "n_pairs": seat_pairs,
                "estimate": float(diff.mean()),
                "ci_lo": lo,
                "ci_hi": hi,
            }
        )

    t0 = time.perf_counter()
    census_rows = _census(master_seed, int(cfg["census_hands"]), int(cfg["census_m"])) if int(cfg["census_hands"]) else []
    mark("census", t0)
    t0 = time.perf_counter()
    loss_rows = _loss_rows(master_seed, min(int(cfg["census_hands"]), 200)) if int(cfg["census_hands"]) else []
    mark("discard_loss_census", t0)
    t0 = time.perf_counter()
    state_rows = _state_rows(master_seed, int(cfg["state_deals"])) if int(cfg["state_deals"]) else []
    mark("pegging_states", t0)

    # --- summaries -------------------------------------------------------
    t0 = time.perf_counter()
    table_digests = {
        "keep_table": table_digest(T),
        "rank_table": hashlib.sha256(np.ascontiguousarray(RT, dtype="<i2").tobytes()).hexdigest(),
        "pair_triple_score": hashlib.sha256(
            np.ascontiguousarray(PAIR_TRIPLE_SCORE, dtype="<i2").tobytes()
        ).hexdigest(),
        "model_mu1": hashlib.sha256(
            np.asarray(model_table("mu1"), dtype="<f8").tobytes()
        ).hexdigest(),
        "model_mu2": hashlib.sha256(
            np.asarray(model_table("mu2"), dtype="<f8").tobytes()
        ).hexdigest(),
    }
    tables_digest_path = summaries / "tables_digest.json"
    tables_digest_path.write_text(json.dumps(table_digests, indent=2) + "\n", encoding="utf-8")

    cells_rows = []
    joint_boot = contrasts["bootstrap"]["boot"] if "contrasts" in locals() else {}
    for cell in cells:
        arr = cell_arrays[cell]
        # Cell intervals reuse the joint resample indices when available; this
        # is both cheaper and coherent with the contrast intervals.
        boot = joint_boot.get(cell)
        if boot is None:
            boot = joint_pair_bootstrap({cell: arr}, n_boot=cfg["n_boot"], seed=master_seed)["boot"][cell]
        lo, hi = percentile_interval(boot)
        cells_rows.append(
            {
                "cell": cell,
                "role": "focal_seat0",
                "n_pairs": n,
                "n_games": n,
                "mean": _fmt(float(arr.mean())),
                "ci_lo": _fmt(lo),
                "ci_hi": _fmt(hi),
                "pegging_points_per_deal": _fmt(float(np.sum(peg_arrays[cell]) / max(1, np.sum(deal_arrays[cell])))),
            }
        )
    _write_csv(
        summaries / "cells.csv",
        ["cell", "role", "n_pairs", "n_games", "mean", "ci_lo", "ci_hi", "pegging_points_per_deal"],
        [
            [r["cell"], r["role"], r["n_pairs"], r["n_games"], r["mean"], r["ci_lo"], r["ci_hi"], r["pegging_points_per_deal"]]
            for r in cells_rows
        ],
    )

    comparisons_rows: list[dict] = []
    decomposition_rows: list[dict] = []
    headline: dict = {
        "mode": mode,
        "n_pairs": n,
        "n_games": n * len(cells),
        "master_seed": master_seed,
        "cells": list(cells),
    }
    if "contrasts" in locals():
        means = contrasts["contrasts"]
        boot = contrasts["boot"]
        for name in ("T", "A", "B", "C", "I"):
            arr = means[name]
            lo, hi = percentile_interval(boot[name])
            adjusted_lo = adjusted_hi = math.nan
            family = "T" if name == "T" else ("P" if name in ("B", "C") else "")
            if family == "P":
                adjusted_lo, adjusted_hi = percentile_interval(boot[name], alpha=0.05 / 2)
            comparisons_rows.append(
                {
                    "comparison": name,
                    "metric": "points_per_game",
                    "n_pairs": n,
                    "n_games": n,
                    "estimate": _fmt(float(arr.mean())),
                    "ci_lo": _fmt(lo),
                    "ci_hi": _fmt(hi),
                    "adjusted_lo": _fmt(adjusted_lo),
                    "adjusted_hi": _fmt(adjusted_hi),
                    "method": "paired percentile bootstrap",
                    "family": family,
                    "effect_dz": _fmt(effect_dz(arr)),
                }
            )
            headline[name] = _fmt(float(arr.mean()))
            headline[f"{name}_ci_lo"] = _fmt(lo)
            headline[f"{name}_ci_hi"] = _fmt(hi)

        t_boot = boot["T"]
        share_boot = bootstrap_ratio(boot["C"], t_boot)
        share_c = float(means["C"].mean() / means["T"].mean()) if means["T"].mean() else math.nan
        slo, shi = percentile_interval(share_boot)

        # The headline contrast is A+B, and it is the one number whose interval
        # must be reproducible from committed inputs.  A+B = (RG-AG)+(EG-RG) =
        # EG-AG per pair, so the per-pair integer series is a committed summary
        # and the joint resample indices give the stored interval.
        ab_boot = boot["A"] + boot["B"]
        ab = float(means["A"].mean() + means["B"].mean())
        ab_lo, ab_hi = percentile_interval(ab_boot)
        ab_share = ab / means["T"].mean() if means["T"].mean() else math.nan
        ab_slo, ab_shi = percentile_interval(bootstrap_ratio(ab_boot, boot["T"]))
        decomposition_rows.append(
            {
                "component": "A+B",
                "estimate": _fmt(ab),
                "ci_lo": _fmt(ab_lo),
                "ci_hi": _fmt(ab_hi),
                "share": _fmt(ab_share),
                "share_ci_lo": _fmt(ab_slo),
                "share_ci_hi": _fmt(ab_shi),
            }
        )
        ab_pairs = cell_arrays["EG"] - cell_arrays["AG"]
        _write_csv(
            summaries / "a_plus_b_pairs.csv",
            ["pair", "EG_minus_AG"],
            [[i, int(round(float(ab_pairs[i])))] for i in range(n)],
        )

        for name in ("T", "A", "B", "C", "I"):
            arr = means[name]
            lo, hi = percentile_interval(boot[name])
            if name == "T":
                share, share_lo, share_hi = 1.0, math.nan, math.nan
            elif name == "C":
                share, share_lo, share_hi = share_c, slo, shi
            elif name in ("A", "B"):
                sb = bootstrap_ratio(boot[name], boot["T"])
                share = float(arr.mean() / means["T"].mean()) if means["T"].mean() else math.nan
                share_lo, share_hi = percentile_interval(sb)
            else:
                share, share_lo, share_hi = math.nan, math.nan, math.nan
            decomposition_rows.append(
                {
                    "component": name,
                    "estimate": _fmt(float(arr.mean())),
                    "ci_lo": _fmt(lo),
                    "ci_hi": _fmt(hi),
                    "share": _fmt(share),
                    "share_ci_lo": _fmt(share_lo),
                    "share_ci_hi": _fmt(share_hi),
                }
            )
        _write_csv(
            summaries / "comparisons.csv",
            [
                "comparison", "metric", "n_pairs", "n_games", "estimate", "ci_lo", "ci_hi",
                "adjusted_lo", "adjusted_hi", "method", "family", "effect_dz",
            ],
            [
                [
                    r["comparison"], r["metric"], r["n_pairs"], r["n_games"], r["estimate"],
                    r["ci_lo"], r["ci_hi"], r["adjusted_lo"], r["adjusted_hi"],
                    r["method"], r["family"], r["effect_dz"],
                ]
                for r in comparisons_rows
            ],
        )
        _write_csv(
            summaries / "decomposition.csv",
            ["component", "estimate", "ci_lo", "ci_hi", "share", "share_ci_lo", "share_ci_hi"],
            [
                [
                    r["component"], r["estimate"], r["ci_lo"], r["ci_hi"],
                    r["share"], r["share_ci_lo"], r["share_ci_hi"],
                ]
                for r in decomposition_rows
            ],
        )

        win = (cell_arrays["EX"] > opp_arrays["EX"]).astype(float)
        wr, wr_lo, wr_hi = cluster_bootstrap_rate(win, n_boot=cfg["n_boot"], seed=master_seed)
        headline.update(
            {
                "share_C": _fmt(share_c),
                "share_C_ci_lo": _fmt(slo),
                "share_C_ci_hi": _fmt(shi),
                "A_plus_B": _fmt(ab),
                "A_plus_B_ci_lo": _fmt(ab_lo),
                "A_plus_B_ci_hi": _fmt(ab_hi),
                "A_plus_B_seed": master_seed,
                "A_plus_B_n_boot": int(cfg["n_boot"]),
                "A_plus_B_method": "paired percentile bootstrap over per-pair EG-AG",
                "A_plus_B_source": "summaries/a_plus_b_pairs.csv",
                "win_rate_T": _fmt(wr),
                "win_rate_T_ci_lo": _fmt(wr_lo),
                "win_rate_T_ci_hi": _fmt(wr_hi),
                "margin_T": _fmt(float((cell_arrays["EX"] - opp_arrays["EX"]).mean())),
                "sigma_T": _fmt(float((cell_arrays["EX"] - cell_arrays["AG"]).std(ddof=1))),
                "sigma_B": _fmt(float((cell_arrays["EG"] - cell_arrays["RG"]).std(ddof=1))),
                "sigma_C": _fmt(float((cell_arrays["EX"] - cell_arrays["EG"]).std(ddof=1))),
            }
        )
        # Realised MDEs at 80% power from the observed paired SD.
        for key, arr_key in (("T", "sigma_T"), ("B", "sigma_B"), ("C", "sigma_C")):
            sigma = float(headline[arr_key])
            z = 2.2414027276049473 if key in ("B", "C") else 1.959963984540054
            headline[f"mde_{key}"] = _fmt((z + 0.8416212335729143) * sigma / math.sqrt(n))

    # Model arm summary and the data-derived dependence flag.
    model_dependent = False
    model_bound = 0.0
    discard_null_bound = 0.0
    model_resolution = 0.0
    model_rows = []
    if "contrasts" in locals():
        b0 = float(contrasts["contrasts"]["B"].mean())
        for model, vals in model_arm.items():
            model_rows.append(
                {
                    "model": model,
                    "model_id_exact": model,
                    "model_id_rank": model,
                    "B": _fmt(vals["B"]),
                    "B_ci_lo": _fmt(vals["B_ci_lo"]),
                    "B_ci_hi": _fmt(vals["B_ci_hi"]),
                    "discard_gain": _fmt(vals["discard_gain"]),
                    "discard_gain_ci_lo": _fmt(vals["discard_gain_ci_lo"]),
                    "discard_gain_ci_hi": _fmt(vals["discard_gain_ci_hi"]),
                    "delta_B": _fmt(vals["delta_B"]),
                    "delta_B_ci_lo": _fmt(vals["delta_B_ci_lo"]),
                    "delta_B_ci_hi": _fmt(vals["delta_B_ci_hi"]),
                    "delta_discard": _fmt(vals["delta_discard"]),
                    "delta_discard_ci_lo": _fmt(vals["delta_discard_ci_lo"]),
                    "delta_discard_ci_hi": _fmt(vals["delta_discard_ci_hi"]),
                    "sd_delta_B": _fmt(vals["sd_delta_B"]),
                    "resolution": _fmt(vals["resolution"]),
                }
            )
            model_bound = max(
                model_bound,
                abs(vals["delta_B_ci_lo"]),
                abs(vals["delta_B_ci_hi"]),
            )
            # Quoted separately so the paper does not apply the B-only bound
            # to the discard null A+B.
            discard_null_bound = max(
                discard_null_bound,
                abs(vals["delta_discard_ci_lo"]),
                abs(vals["delta_discard_ci_hi"]),
            )
            model_resolution = max(model_resolution, vals["resolution"])
            sign_flip = (vals["B"] > 0) != (b0 > 0)
            outside = vals["delta_B_ci_lo"] < -0.20 or vals["delta_B_ci_hi"] > 0.20
            model_dependent = model_dependent or sign_flip or outside
        _write_csv(
            summaries / "model_arm.csv",
            [
                "model", "model_id_exact", "model_id_rank", "B", "B_ci_lo", "B_ci_hi",
                "discard_gain", "discard_gain_ci_lo", "discard_gain_ci_hi",
                "delta_B", "delta_B_ci_lo", "delta_B_ci_hi",
                "delta_discard", "delta_discard_ci_lo", "delta_discard_ci_hi",
                "sd_delta_B", "resolution",
            ],
            [
                [
                    r["model"], r["model_id_exact"], r["model_id_rank"], r["B"],
                    r["B_ci_lo"], r["B_ci_hi"], r["discard_gain"],
                    r["discard_gain_ci_lo"], r["discard_gain_ci_hi"],
                    r["delta_B"], r["delta_B_ci_lo"], r["delta_B_ci_hi"],
                    r["delta_discard"], r["delta_discard_ci_lo"], r["delta_discard_ci_hi"],
                    r["sd_delta_B"], r["resolution"],
                ]
                for r in model_rows
            ],
        )
    headline["model_dependent"] = bool(model_dependent)
    headline["model_bound"] = _fmt(model_bound)
    headline["discard_null_bound"] = _fmt(discard_null_bound)
    headline["model_resolution"] = _fmt(model_resolution)

    if census_rows:
        _write_csv(
            summaries / "crib_model_sensitivity.csv",
            ["hand_id", "model", "chosen_pair", "ev", "agreement", "loss_vs_primary", "loss_per_game"],
            [
                [
                    r["hand_id"], r["model"], f"{r['chosen_pair'][0]}-{r['chosen_pair'][1]}",
                    _fmt(r["ev"]), r["agreement"], _fmt(r["loss_vs_primary"]),
                    _fmt(r["loss_per_game"]),
                ]
                for r in census_rows
            ],
        )

    if pimc_rows:
        _write_csv(
            summaries / "pimc.csv",
            ["replicate", "gap", "ci_lo", "ci_hi", "M", "acceptance_rate"],
            [
                [
                    r["replicate"], _fmt(r["gap"]), _fmt(r["ci_lo"]), _fmt(r["ci_hi"]),
                    r["M"], _fmt(r["acceptance_rate"]),
                ]
                for r in pimc_rows
            ],
        )
        gaps = [r["gap"] for r in pimc_rows]
        headline["pimc_gap"] = _fmt(float(np.mean(gaps)))
        headline["pimc_gap_ci_lo"] = _fmt(min(r["ci_lo"] for r in pimc_rows))
        headline["pimc_gap_ci_hi"] = _fmt(max(r["ci_hi"] for r in pimc_rows))
        c_val = float(headline.get("C", "nan"))
        inflated = np.isfinite(c_val) and min(r["ci_lo"] for r in pimc_rows) > 0.5 * c_val
        headline["pegging_inflated"] = bool(inflated)
    else:
        headline["pimc_gap"] = ""
        headline["pimc_gap_ci_lo"] = ""
        headline["pimc_gap_ci_hi"] = ""
        headline["pegging_inflated"] = False

    if loss_rows:
        _write_csv(
            summaries / "discard_loss.csv",
            ["level", "hand_id", "loss"],
            [[r["level"], r["hand_id"], _fmt(r["loss"])] for r in loss_rows],
        )

    if state_rows:
        _write_csv(
            summaries / "pegging_states.csv",
            ["deal_id", "states", "memo_entries"],
            [[r["deal_id"], r["states"], r["memo_entries"]] for r in state_rows],
        )

    if seat_rows:
        _write_csv(
            summaries / "seat_role.csv",
            ["role", "n_pairs", "estimate", "ci_lo", "ci_hi"],
            [[r["role"], r["n_pairs"], _fmt(r["estimate"]), _fmt(r["ci_lo"]), _fmt(r["ci_hi"])] for r in seat_rows],
        )
        headline["seat_role_diff"] = _fmt(seat_rows[0]["estimate"])
        headline["seat_role_ci_lo"] = _fmt(seat_rows[0]["ci_lo"])
        headline["seat_role_ci_hi"] = _fmt(seat_rows[0]["ci_hi"])

    headline["tables_digest"] = table_digests
    (summaries / "headline.json").write_text(json.dumps(headline, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    mark("summaries", t0)

    # Figures are produced only from the committed summaries.
    t0 = time.perf_counter()
    make_all_figures(summaries, figures)
    mark("figures", t0)

    # Config digest and raw per-pair log.
    config = {
        "master_seed": master_seed,
        "cells": list(cells),
        "models": ["uniform", "mu1", "mu2"],
        "pimc": {"M": int(cfg["pimc_m"]), "pairs": pimc_pairs},
        "table_digests": table_digests,
        "n_pairs": n,
        "code_version": "0.1.0",
    }
    config_json = json.dumps(config, sort_keys=True, separators=(",", ":"))
    config_digest = hashlib.sha256(config_json.encode("utf-8")).hexdigest()
    t0 = time.perf_counter()
    raw_dir = outdir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"{config_digest}.jsonl"
    with open(raw_path, "w", encoding="utf-8") as fh:
        for item in pair_results:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    mark("raw_log", t0)

    # Report and explorer are self-contained HTML files.
    from .report import write_report

    t0 = time.perf_counter()
    write_report(summaries, reports, mode=mode)
    mark("report", t0)

    try:
        git_sha = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        git_sha = ""
    try:
        prereg_sha = subprocess.check_output(
            ["git", "log", "--format=%H", "--", "docs/preregistration.md"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip().splitlines()[-1]
    except Exception:
        prereg_sha = ""

    timings["total"] = time.perf_counter() - started_all
    manifest = {
        "mode": mode,
        "master_seed": master_seed,
        # The smoke seed is a property of the protocol, not only of smoke runs;
        # recording it everywhere keeps the manifest self-describing.
        "smoke_seed": SMOKE_SEED,
        "prereg_sha": prereg_sha,
        "git_commit": git_sha,
        "n_pairs": n,
        "n_games": n * len(cells),
        "cells": {cell: {"discard": CELLS[cell].discard, "pegging": CELLS[cell].pegging, "model": CELLS[cell].model} for cell in cells},
        "models": ["uniform", "mu1", "mu2"],
        "model_arm_models": {model: {"exact": model, "rank": model} for model in model_arm},
        # Three games per pair: one shared AX game plus the two PIMC replicates.
        # The prereg/doc deviation records why the AX clairvoyant game is reused.
        "pimc": {
            "M": int(cfg["pimc_m"]),
            "replicates": 2,
            "pairs": pimc_pairs,
            "games_per_pair": 3,
            "games": 3 * pimc_pairs,
        },
        # Four played games per pair; the AG baseline comes from the main campaign.
        "model_arm": {
            "pairs": model_pairs,
            "M": int(cfg["model_m"]),
            "games_per_pair": 4,
            "games": 4 * model_pairs,
            "ag_base": "main_campaign",
        },
        "python": platform.python_version(),
        "numpy": np.__version__,
        "table_digests": table_digests,
        # M and seed of the offline 91-entry tables (SPEC §3.6: M = 20,000).
        "model_tables": model_table_metadata(),
        "config_digest": config_digest,
        "commands": {
            "mode": mode,
            "workers": workers,
            "outdir": str(outdir.relative_to(ROOT)) if outdir.is_relative_to(ROOT) else str(outdir),
        },
        "core_count": os.cpu_count(),
        "timings": timings,
        "raw_log": str(raw_path.relative_to(ROOT)) if raw_path.is_relative_to(ROOT) else str(raw_path),
    }
    (outdir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return {
        "outdir": outdir,
        "cells": cell_arrays,
        "opponent": opp_arrays,
        "deals": deal_arrays,
        "pegging": peg_arrays,
        "pimc": pimc_rows,
        "model_arm": model_arm,
        "census": census_rows,
        "headline": headline,
        "manifest": manifest,
    }
