# Preregistration (frozen before the final campaign)

Date: 2026-11-29. This file is written and committed before any full campaign
run. Its commit SHA is recorded as `prereg_sha` in `artifacts/manifest.json`, and
`test_prereg_predates_run` asserts that it is an ancestor of the run commit.

## Hypotheses and decision rules

Two-sided α = 0.05. Every interval is 95% unless it is a family-adjusted
interval. All gaps are points per game.

| ID | Hypothesis | Metric | Direction | Test | Support rule |
|---|---|---|---|---|---|
| H1 | `D_exact + P_exact` beats `D_add + P_greedy` | `T = y[EX] − y[AG]` | > 0 | joint paired bootstrap, family T | supported iff the family-T interval excludes 0 |
| H2 | hand-conditioned crib term beats a rank-only table at the same model and greedy pegging | `B = y[EG] − y[RG]` | > 0 | joint paired bootstrap, family P | supported iff the family-P adjusted interval excludes 0 |
| H3 | exact pegging beats greedy pegging at fixed exact discard | `C = y[EX] − y[EG]` | > 0 | joint paired bootstrap, family P | supported iff the family-P adjusted interval excludes 0 |
| H4 | the pegging share is estimable | `C/T` | estimation only | ratio recomputed inside each resample | reported only when the family-T interval for `T` excludes 0; no threshold |
| H5 | the headline is not an artefact of the uniform crib model | `B(m)` for m ∈ {self-interested, adversarial-oracle} | sign preserved, `abs(change) ≤ 0.20` | model-matched game arm, n = 2,400 pairs, plus the 1,000-hand census | bounded wording only if both models keep the sign and the difference CI lies inside ±0.20; otherwise report the dependence bound |
| H6 | clairvoyant pegging is not materially inflated | `C_clair − C_pimc` | > 0 | paired bootstrap on 2,000 games per replicate, two replicates | if the interval lower bound exceeds `0.5·C`, label `C` substantially inflated and quote the PIMC value |

Family T has one test; its interval is unadjusted. Family P has two tests; its
decision interval uses coverage `1 − α/2`, i.e. z = 2.24140, and the raw 95%
interval is printed beside it.

## Estimand and design

Unit: the deal-stream pair index. One shared pair set of **15,600 pairs** is
used by all seven cells; the focal player is always seat 0 against the fixed
`D_add + P_greedy` opponent. Cells: `AG`, `AX`, `RG`, `RX`, `EG`, `EX`, `HG`.
The exact identity is

```
T = y[EX] − y[AG]
A = y[RG] − y[AG]
B = y[EG] − y[RG]
C = y[EX] − y[EG]
T = A + B + C
```

`A+B` is the discard-only gain; `C/T` is the pegging share. The identity is
asserted in every bootstrap resample.

## Sample size

Planning SDs: 10.0 for `T`, 6.0 for `B`, 8.0 for `C` (from the 600-pair sizing
pilot and the spec's conservative planning values). With `z_0.80 = 0.84162`:

```
H1: ((1.95996 + 0.84162)·10.0/0.25)² = 12,558.1 → 12,600
H2: ((2.24140 + 0.84162)· 6.0/0.15)² = 15,208.1 → 15,600
H3: ((2.24140 + 0.84162)· 8.0/0.20)² = 15,208.1 → 15,600
```

`n = 15,600` pairs is the freeze value. Games: 15,600 × 7 = 109,200. The sizing
cap is 24,000 pairs; if the pilot's σ̂ exceeds the planning value, n is
recomputed and rounded to 600 before the freeze. No optional stopping.

## Seeds and determinism

`numpy.random.SeedSequence(master_seed=20261129)` with explicit spawn keys per
experiment and pair; the smoke seed is 20261130. Results must be invariant to
worker count; `test_worker_count_invariance` compares 1 versus 4 workers on a
300-pair subset, and the reduction writes each pair into a fixed-index slot.

## Frozen selection rules

The four discard levels (`D_hand`, `D_add`, `D_rank`, `D_exact`), the two
pegging levels (`P_greedy`, `P_exact`), the three crib models (uniform,
self-interested, adversarial-oracle), the lexicographic-smallest keep tie-break,
Schell's published tables, the star classes used only by the decision-level
`D_star` comparison, α, the families, the tolerances and n are frozen here.

## Stopping, exclusions, robustness

No optional stopping. A pair may be dropped only if a worker raised an exception;
the seed, traceback and drop count are logged in the manifest, and any nonzero
drop count voids the run. No hand, deal, game or pair is dropped as an outlier.
Games that end on the first deal are kept.

Robustness battery: R1 independent odd/even seed split; R2 margin and win rate;
R2′ scripted versus adaptive greedy pegging; R3 own-points versus net-differential
pegging objective; R4 crib-model sensitivity; R5 PIMC clairvoyance check; R6
determinism across worker counts.

## Validation gates

`test_martin_exact` reproduces the exact fraction
`7,767,205,480 / 936,491,920 = 8.293937528046…` over all 20,358,520 hands and is
marked slow. `test_headline_values_match_summary`, the anti-artefact test and the
component identity run against committed summaries.
