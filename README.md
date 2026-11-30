# cribbage-exact-crib-value

**Question.** In two-player six-card cribbage to 121, how many points per game
does a player gain by replacing Schell's static crib table and greedy pegging
with an exact conditional crib evaluation under a declared uniform
opponent-discard model and exact best-response pegging, against the documented
`D_add + P_greedy` baseline — and how does that gain split into the table/model
change, crib hand conditioning, and pegging?

**Headline.** On **15,600** shared paired deals (**109,200** games), exact
crib/discard modelling does **not** measurably improve play over the documented
`D_add + P_greedy` baseline: the discard-only gain is `A + B = −0.014` points
per game (95% CI [−0.066, 0.039]). The measured gain is a pegging gain. The
exact best-response policy gains `C = 6.022` points per game ([5.883, 6.167]),
but it is **clairvoyant**, so that is an upper bound. Under the legally informed
PIMC policy the implied pegging gain is about **3.147** points per game (`C`
minus the **2.876**-point clairvoyant-minus-PIMC gap; its replicate envelope
[2.450, 3.316] is the union of the two replicate 95% intervals, not a CI for
their mean; derived from the committed components, no separate interval is
stored), and the total PIMC gain over the baseline is about **3.133** (`T`
minus the gap).
The exact decomposition, stated after that primary result, is `T = A + B + C`:
`T = 6.008` ([5.867, 6.151]), table/model change `A = −0.032` ([−0.082, 0.021])
and crib hand conditioning `B = 0.018` ([−0.028, 0.064]). The discard null is
conditional on the declared uniform crib model: the sensitivity arm bounds the
observed change in `B` at 0.264177 points per game and in the discard null
`A + B` at 0.302917, but its realised `delta_B` resolution is 0.293522 points
per game, so a smaller `B` dependence is unresolved, not excluded (the `A + B`
bound is not separately powered).

The repository description, identical to the GitHub description:

> Exact crib valuation and exact best-response pegging against the documented
> `D_add + P_greedy` human baseline on shared paired deals; not perfect cribbage.

## What this is / what it is not

This is a paired measurement of the exact crib evaluator plus exact pegging
against one named human baseline, with an exact additive decomposition
(`T = A + B + C`) computed on one shared set of deals. The crib expectation is
exact under an explicit, declared uniform model of the opponent's discard. The
hand-expectation term is exact over all 46 starters, using a table over all
270,725 keeps. The pegging solver is an exact best response to the fixed greedy
opponent. All intervals are paired bootstraps over deals.

This is **not** perfect cribbage, and the discard result is a null, not an
improvement. Three limits matter more than the rest. First, the exact pegging
policy is **clairvoyant**: it sees the opponent's remaining cards, so `C` is an
upper bound on legally informed pegging play, not a human-attainable skill
estimate. A PIMC arm that uses only public information and the declared model
measures a **clairvoyant-minus-PIMC gap** of **2.876 points per game** (replicate
envelope [2.450, 3.316], the union of the two replicate 95% intervals): the
amount by which clairvoyance beats PIMC, **not** PIMC's gain over the baseline.
Subtracting that gap from `C` puts the PIMC pegging gain at about 3.147 points
per game, and the total PIMC gain over the baseline at about 3.133 (`T` minus
the gap). Under the preregistered rule the pegging component is not labelled
substantially inflated, so the clairvoyant `C` is reported as an upper bound
and the PIMC value as the legally informed alternative. Second, the
crib model is an assumption: the headline is conditional on it, and the
sensitivity arm bounds the observed `B` change at 0.264177 and the `A + B`
change at 0.302917 while resolving only a `B` change of 0.293522 points per
game or larger at 2,400 pairs, so smaller dependence is unresolved, not
excluded. Third, the opponent is fixed at
`D_add + P_greedy`, the focal player is always the first dealer, and
score-state-dependent play is out of scope. A reader must not infer that either
the 6.0 clairvoyant total or the ~3.1 legally informed PIMC gain is what a human
gains by playing "perfectly"; both are measured against one fixed opponent, in
one seat.

## Reproduce

```sh
make setup     # uv venv + numpy, pytest, matplotlib
make test      # pytest, fast suite (slow prior-result test excluded)
make smoke     # 150 pairs, one core; schema/reproducibility check
make full      # 15,600 pairs, 12 workers (the campaign of record)
make verify    # recompute the headline and prior result from committed inputs
```

Measured wall time on the reference machine (12 cores, Python 3.12, numpy 2.5.5):
`make smoke` **14.5 s** (cap 180 s), `make full` **563.8 s = 9.4 min** (cap
15 min), `make verify` about **36 s** (dominated by the exact prior-result
check), `make test` about **30 s**. The full run's stage timings are in the table below.

| Stage | Wall time (s) |
|---|---:|
| tables (keep table, rank table) | 0.67 |
| main campaign, 15,600 × 7 games | 65.81 |
| statistics, 10,000 bootstrap resamples | 1.48 |
| PIMC arm, 1,000 pairs | 277.91 |
| crib-model arm, 2,400 pairs | 149.54 |
| seat-role arm, 2,400 pairs | 5.74 |
| crib-model census, 1,000 hands | 58.10 |
| discard-loss census, 200 deals | 1.80 |
| pegging-state measurement, 400 deals | 0.20 |
| summaries, figures, report, raw log | 1.76 |
| unattributed process overhead | 0.76 |
| **total** | **563.78** |

Artifact map:

| Path | Content |
|---|---|
| `artifacts/manifest.json` | seed, versions, cells, config digest, table digests, commands, timings |
| `artifacts/summaries/headline.json` | every number quoted here, including the `A+B` interval and its seed/resample count |
| `artifacts/summaries/a_plus_b_pairs.csv` | the 15,600 per-pair `EG − AG` integer series that reproduces the headline interval |
| `artifacts/summaries/cells.csv` | seven cell means with intervals |
| `artifacts/summaries/decomposition.csv` | `T`, `A`, `B`, `C`, `I` and shares |
| `artifacts/summaries/comparisons.csv` | contrasts, raw and Holm-adjusted intervals |
| `artifacts/summaries/model_arm.csv` | model-matched `B(m)` and `delta_B` |
| `artifacts/summaries/pimc.csv` | two PIMC replicates and the clairvoyant-minus-PIMC gap |
| `artifacts/summaries/crib_model_sensitivity.csv` | 1,000-hand decision census |
| `artifacts/summaries/discard_loss.csv` | per-deal discard loss by policy level |
| `artifacts/summaries/pegging_states.csv` | solver state counts per sampled deal (timing is in the manifest) |
| `artifacts/figures/fig01…fig07` | the seven committed figures |
| `artifacts/reports/index.html` | static report, no external requests |
| `artifacts/reports/explorer.html` | interactive discard ranker with model and role labels |

![Decomposition](artifacts/figures/fig02_decomposition.png)

*Figure 2.* The total gap `T` and its three components in points per game, with
95% paired-bootstrap intervals; n = 15,600 paired deals. `A + B` is the
discard-only gain; `C` is pegging.

## Results

| Quantity | Estimate (points/game) | 95% CI | n |
|---|---:|---|---|
| `A + B` discard-only gain | −0.013718 | [−0.065897, 0.038591] | 15,600 pairs |
| `A` table/model change (Schell → uniform rank table) | −0.032179 | [−0.081603, 0.020580] | 15,600 pairs |
| `B` crib hand conditioning at fixed model | 0.018462 | [−0.027694, 0.063784] | 15,600 pairs |
| `C` pegging (greedy → exact best response), clairvoyant | 6.022179 | [5.883200, 6.166667] | 15,600 pairs |
| `C` under PIMC (implied `C − gap`) | 3.146679 | — | derived from committed components |
| `T` exact evaluator + exact pegging vs baseline | 6.008462 | [5.866599, 6.151096] | 15,600 pairs / 109,200 games |
| `C / T` pegging share | 1.002283 | [0.993589, 1.011053] | 15,600 pairs |
| Clairvoyance gap (`C_clair − C_pimc`, not PIMC gain) | 2.875500 | [2.450000, 3.316000] (replicate envelope) | 1,000 pairs, two replicates |
| PIMC total gain over baseline (implied `T − gap`) | 3.132962 | — | derived from committed components |
| Crib-model dependence bound, `B` only | 0.264177 | — | 2,400 pairs, two models |
| Crib-model dependence bound, discard null `A + B` | 0.302917 | — | 2,400 pairs, two models |
| Focal win rate under `EX` vs `AG` | 0.913269 | [0.908846, 0.917566] | 15,600 games |

Precision: the realised 80%-power MDE at this n is 0.206 points per game for
`T`, 0.072 for `B`, and 0.227 for `C` (from the observed paired SDs 9.205,
2.904 and 9.181). Both `A` and `B` are null results with intervals that cross
zero, and so is their sum `A + B = −0.014` [−0.066, 0.039]: the table/model
change and hand conditioning are not distinguishable from zero at this n,
while `C` is large and clear. The exact identity holds per pair, so the
components sum to `T` by construction.

**Robustness verdicts.**

| Check | Result | Verdict |
|---|---|---|
| R2 alternative metrics | win rate 91.33% [90.88%, 91.76%]; mean margin 24.736 points/game (point estimate) | agrees in sign with `T`; component-level win rates were not produced |
| R4 crib model | `B(μ1) = −0.012` [−0.168, 0.148], `B(μ2) = 0.070` [−0.084, 0.225]; `delta_B` intervals [−0.180, 0.196] and [−0.090, 0.264]; `A+B` change [−0.225, 0.068] and [−0.303, 0.078] | dependence **not excluded**; `B` bound 0.264177, `A+B` bound 0.302917 |
| R5 PIMC | gap 2.876, replicate envelope [2.450, 3.316]; replicates 2.826 and 2.925 | clairvoyance does not trigger the "substantially inflated" rule |
| R6 determinism | 1 vs 4 workers, 300 pairs and a state-count run: identical SHA-256 for every summary and figure | agrees |
| R1 independent seed split | not run in this campaign | **deviation**; see `docs/results.md` |
| R2′ scripted vs adaptive greedy | not run in this campaign | **deviation**; see `docs/results.md` |
| R3 own-points vs net-differential pegging | not run in this campaign | **deviation**; see `docs/results.md` |

**Crib-model dependence, plainly.** The model arm re-runs the hand-conditioning
contrast under a self-interested opponent model (μ1) and an adversarial-oracle
bound (μ2), with both arms of each contrast using the same model. Under μ1 the
point estimate of `B` is negative while the full-sample primary `B` is positive
(a sign change); under μ2 it stays positive. The largest
absolute end of a `delta_B` interval is **0.264177** points per game; the
corresponding change in the discard null `A + B` is bounded at **0.302917**.
Those are bounds on what this arm observed, not proof that the model does not
matter. The arm's realised 80%-power MDE for `delta_B` is **0.293522** at 2,400
pairs, so a smaller `B` change would be unresolved even if present; the `A + B`
bound is not separately powered. The decision-level census is consistent with
movement: switching μ0 → μ1 changes the chosen discard on 154 of 1,000 sampled
hands, and μ0 → μ2 on 195 of 1,000. The honest statement is: `B`'s model
dependence is bounded at 0.264177 and `A + B`'s at 0.302917 at this precision,
and neither is excluded.

**Validation.** Independently of the game path, the scorer reproduces Martin's
exact upper bound: 7,767,205,480 / 936,491,920 = 8.293937528046…, i.e.
**8.293938** at six decimals, over all 20,358,520 six-card hands. The pegging
fixture erratum is fixed: the sequence `6,7,8,10` scores `[0,0,3,2]` (the 6-7-8
suffix is a run of three, then 31 scores 2), not the earlier `[0,0,0,2]`.

## Limitations

1. **Clairvoyant pegging.** `C` sees the opponent's remaining cards. It is an
   upper bound on legally informed play, not attainable skill, and it is a best
   response to one fixed greedy opponent rather than an equilibrium value. The
   PIMC arm measures a **clairvoyant-minus-PIMC gap** of 2.876 points per game
   with replicate 95% intervals spanning [2.450, 3.316], not PIMC's gain over
   the baseline; that implied total gain is
   3.133 points per game (`T` minus the gap; equivalently 3.147 pegging less
   the 0.014 discard term). The gap prices the assumption but does not remove
   it.
2. **One crib model, bounded dependence.** The headline is conditional on the
   uniform opponent-discard model. The sensitivity arm bounds the observed `B`
   change at 0.264177 and the `A + B` change at 0.302917, but its realised
   `delta_B` resolution is 0.293522 at 2,400 pairs; model dependence below that
   is unresolved, not absent.
3. **One baseline, one seat, no score state.** The opponent is always
   `D_add + P_greedy`; the focal player is always the first dealer; play does
   not condition on the score. The seat-role arm is descriptive (8.210 [7.789,
   8.640] as first non-dealer) and is in no family. Match rules, muggins and
   skunk stakes are out of scope, so the numbers do not transfer to match play.

## Links

- [ARTICLE.md](ARTICLE.md) — the mini-paper
- [docs/preregistration.md](docs/preregistration.md) — frozen design and hypotheses
- [docs/method.md](docs/method.md) — rules, policies and modelling costs
- [docs/results.md](docs/results.md) — every experiment, timing and traceability table
- [docs/references.md](docs/references.md) — verified citations with fetch dates
- [LICENSE](LICENSE) — MIT, DimAss, 2026
