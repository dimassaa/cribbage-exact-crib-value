# Results

All numbers below come from the full campaign committed under `artifacts/`.
Smoke artifacts (`artifacts/smoke/`) are schema and reproducibility checks and
are never quoted as findings. The campaign of record is the `full` mode run
recorded in `artifacts/manifest.json`:

- master seed `20261129`; Python 3.12.14; numpy 2.5.5; 12 cores.
- config digest `731ee1749b8cd144ce4b782527f499435d9c4fd5eca0e4ce1ea80ef8d094f078`.
- run commit `35b7b9a6c7c1a8658d08e0239b08a3bb6721f793`; preregistration
  commit `b3a84f3ce0c88a199051bda95a3c0f253960a3ee` (an ancestor of the run).
- raw per-game log
  `artifacts/raw/731ee1749b8cd144ce4b782527f499435d9c4fd5eca0e4ce1ea80ef8d094f078.jsonl`
  (gitignored; never needed to read a summary).

## Experiments

Every experiment is one stage of `make full` unless a separate command is named.
"Games" counts full games; the census and loss stages count deals or hands, not
games. `seed_for(master, experiment, pair, cell)` is
`SeedSequence(20261129, spawn_key=(experiment, pair, cell))`.

| ID | Experiment | Command | Seed | n | Games | Wall (s) | Output files |
|---|---|---|---|---:|---:|---:|---|
| E1 | keep/rank tables | `make full` (stage `tables`) | none (deterministic) | 270,725 keeps; 6,188 rank rows | — | 0.67 | `summaries/tables_digest.json` |
| E2 | main campaign, 7 cells | `make full --workers 12` | master 20261129, exp 0 (decks), exp 1 (per cell) | 15,600 pairs | 109,200 | 65.81 | `cells.csv`, `comparisons.csv`, `decomposition.csv`, `headline.json` |
| E3 | statistics | inside E2 (stage `statistics`) | integer 20261129 | 15,600 pairs, 10,000 resamples | — | 1.51 | `cells.csv`, `comparisons.csv`, `decomposition.csv` |
| E4 | PIMC arm | `make full` (stage `pimc_arm`) | exp 2 | 1,000 pairs, 2 replicates | 3,000 (1,000 shared `AX` + 2,000 PIMC) | 277.91 | `pimc.csv` |
| E5 | crib-model arm | `make full` (stage `model_arm`) | exp 3 | 2,400 pairs; game-level M = 200, table M = 20,000 | 9,600 model-arm games + 2,400 `AG` reference games reused from E2 | 149.54 | `model_arm.csv` |
| E6 | seat-role arm | `make full` (stage `seat_arm`) | exp 4 | 2,400 pairs | 4,800 | 5.74 | `seat_role.csv` |
| E7 | crib-model census | `make full` (stage `census`) | exp 5 | 1,000 hands × 3 models | 3,000 model evaluations, M = 200 | 58.10 | `crib_model_sensitivity.csv` |
| E8 | discard-loss census | `make full` (stage `discard_loss_census`) | exp 7 | 200 deals × 4 levels | 800 rows | 1.80 | `discard_loss.csv` |
| E9 | pegging-state measurement | `make full` (stage `pegging_states`) | exp 6 | 400 deals | — | 0.20 | `pegging_states.csv` |
| E10 | summaries, figures, report, raw log | `make full` | — | — | — | 1.76 | `summaries/*`, `figures/*`, `reports/*` |
| E11 | prior-result validation | `make verify` / `python scripts/verify_prior_result.py` | none | 20,358,520 hands | — | 36 | console fraction; asserted by `test_martin_exact` (slow) |
| E12 | determinism | `make test` (`test_worker_count_invariance`, `test_state_summaries_are_deterministic...`) | 20261132 | 300 pairs; 20 pairs with 6 state deals | 600 + 40 | fast-suite | temp dirs only |

The two committed 91-entry model tables are built offline by
`make model-tables` at SPEC §3.6's M = 20,000 draws per entry; the build took
256.07 s for μ1 and 333.05 s for μ2 on this machine. `make full` does not
rebuild them: it loads the committed JSON, hashes it, and records M and the seed
in `tables_digest.json`/`manifest.json`. The offline cost is therefore outside
the campaign wall time below.

Total campaign wall time: **563.78 s = 9.4 min** on 12 cores (cap 15 min).
Total evaluated games: 109,200 + 3,000 + 9,600 + 4,800 = **126,600**, plus the
census/state deals above.

### Measured stage timings

From `artifacts/manifest.json["timings"]` (seconds):

| Stage | Wall |
|---|---:|
| tables | 0.673542 |
| main_campaign | 65.810148 |
| statistics | 1.477571 |
| pimc_arm | 277.914975 |
| model_arm | 149.537727 |
| seat_arm | 5.739468 |
| census | 58.103746 |
| discard_loss_census | 1.800304 |
| pegging_states | 0.203568 |
| summaries | 0.569374 |
| figures | 1.100380 |
| report | 0.004574 |
| raw_log | 0.085930 |
| unattributed overhead | 0.763557 |
| **total** | **563.784866** |

The listed stages sum to 563.021308 s; the remaining 0.763557 s is process
overhead outside the marked stages. The smoke path (`make smoke`, 150 pairs, one
worker) measured **14.48 s** in `artifacts/smoke/manifest.json`, against the
180 s cap. The full run is under its cap by 5.6 minutes.

## Headline

Estimator: mean of the per-pair contrast; joint paired percentile bootstrap,
10,000 resamples; n = 15,600 pairs. Source: `summaries/comparisons.csv`,
`summaries/decomposition.csv`, `summaries/headline.json` and, for the `A+B`
interval, `summaries/a_plus_b_pairs.csv`.

Exact crib/discard modelling does **not** measurably improve play over the
baseline. The discard-only gain is `A + B = −0.013718` points per game (95% CI
[−0.065897, 0.038591]); the table/model change `A` and hand conditioning `B`
are both null results. The measured gain is a pegging gain: `C = 6.022179`
[5.883200, 6.166667] under the clairvoyant exact policy, which is an upper
bound, and about 3.147 under the legally informed PIMC policy (see the PIMC
section). The total `T = A + B + C = 6.008462` [5.866599, 6.151096] is reported
after that primary result, not as the headline.

| Quantity | Estimate | 95% CI | Adjusted CI | n | d_z |
|---|---:|---|---|---:|---:|
| `A + B` discard-only | −0.013718 | [−0.065897, 0.038591] | — | 15,600 | — |
| `A` table/model change | −0.032179 | [−0.081603, 0.020580] | — | 15,600 | −0.009782 |
| `B` hand conditioning | 0.018462 | [−0.027694, 0.063784] | [−0.034551, 0.069873] | 15,600 | 0.006357 |
| `C` pegging (clairvoyant) | 6.022179 | [5.883200, 6.166667] | [5.861152, 6.185000] | 15,600 | 0.655934 |
| `T` total | 6.008462 | [5.866599, 6.151096] | — | 15,600 | 0.652758 |
| `I` non-additivity | −0.010449 | [−0.055518, 0.035260] | — | 15,600 | −0.003572 |
| `C / T` pegging share | 1.002283 | [0.993589, 1.011053] | — | 15,600 | — |
| win rate, `EX` vs `AG` | 0.913269 | [0.908846, 0.917566] | — | 15,600 | — |
| head-to-head margin | 24.736026 | not stored | — | 15,600 | — |

The identity `A + B + C − T = 0` holds per pair and in every resample; the
summary check is in `scripts/verify.py` with tolerance 2e-6 for six-decimal
storage. Precision: realised paired SDs 9.204728 (`T`), 2.904253 (`B`) and
9.181072 (`C`); 80%-power MDEs 0.206468, 0.071688 and 0.226625 points per game.
`A` and `B` are null results: their intervals cross zero, and so does the
interval for `A + B`. `C` is large and its interval is far from zero. Of the
total, 100.2% is pegging and the discard-only gain is −0.013718.

The discard null is conditional on the declared uniform crib model. The
sensitivity arm bounds the observed change in the hand-conditioning component
`B` at 0.264177 points per game and the change in the discard null `A + B` at
0.302917; at 2,400 pairs its realised 80%-power `delta_B` resolution is 0.293522
points per game, so a smaller `B` change is unresolved, not excluded.

### Cell means

Source: `summaries/cells.csv`. All seven cells are the focal player in seat 0,
15,600 pairs each.

| Cell | Discard | Pegging | Mean | 95% CI | Pegging points/deal |
|---|---|---|---:|---|---:|
| `AG` | `D_add` | greedy | 114.124423 | [113.958966, 114.288654] | 6.273033 |
| `AX` | `D_add` | exact | 120.132692 | [120.074229, 120.191218] | 5.717287 |
| `RG` | `D_rank` | greedy | 114.092244 | [113.924997, 114.258915] | 6.267173 |
| `RX` | `D_rank` | exact | 120.124872 | [120.066152, 120.183271] | 5.713667 |
| `EG` | `D_exact` | greedy | 114.110705 | [113.941473, 114.276351] | 6.263076 |
| `EX` | `D_exact` | exact | 120.132885 | [120.074357, 120.191987] | 5.710197 |
| `HG` | `D_hand` | greedy | 113.060769 | [112.883460, 113.234364] | 6.329905 |

The exact-pegging cells differ from each other by less than 0.01 points per
game; the pegging level is the large move.

## PIMC (clairvoyance) arm

Source: `summaries/pimc.csv`; discard fixed at `D_add`, opponent `AG`, M = 32.
Each replicate compares 1,000 clairvoyant `AX` games with 1,000 PIMC games on
the same pairs; the shared `AX` reference is reused by both replicates.

| Replicate | Gap (points/game) | 95% CI | M | Acceptance |
|---|---:|---|---:|---:|
| 1 | 2.826000 | [2.450000, 3.214025] | 32 | 0.126981 |
| 2 | 2.925000 | [2.546000, 3.316000] | 32 | 0.127019 |
| reported (`headline.json`) | 2.875500 | [2.450000, 3.316000] | 32 | — |

The measured quantity is the **clairvoyant-minus-PIMC gap**: the paired
difference between the clairvoyant `AX` total and the PIMC total on the same
deals, in points per game. It is **not** the PIMC gain over the baseline, and
it is not a discard effect (discard is fixed at `D_add` in both arms). The
reported gap is 2.875500 points per game, the mean of the two replicate
estimates; its 95% CI [2.450000, 3.316000] is the envelope of the two replicate
intervals (the lower of the lower bounds and the higher of the upper bounds),
not a bootstrap interval for their mean. The committed summaries do not persist
an absolute PIMC mean, so the implied component values are arithmetic on
committed quantities: the PIMC pegging gain is
`C − gap = 6.022179 − 2.875500 = 3.146679` points per game, and the total PIMC
gain over the baseline is `T − gap = 6.008462 − 2.875500 = 3.132962`
(3.146679 pegging plus the −0.013718 discard term). No separate interval is
stored for either implied value. Because the arm fixes discard at `D_add`, its
own clairvoyant reference is `AX` versus `AG` (`T = 6.008462`), while the 3.147
pegging value uses the preregistered component reading `C_clair − C_pimc` with
`C` from the exact-discard decomposition; both readings give the same total,
3.132962.

H6 rule: label `C` "substantially inflated" only if the lower bound exceeds
`0.5·C = 3.0110895`. The lower bound is 2.450, so the flag
`pegging_inflated` is false and the abstract quotes the clairvoyant value as an
upper bound alongside the implied PIMC value. The replicate difference is 0.099,
below the noise threshold; the M = 64 re-run did not fire.

## Crib-model arm and census

Source: `summaries/model_arm.csv`, `summaries/crib_model_sensitivity.csv`. The
game arm is model-matched: `D_exact(m)` vs `D_rank(m)` with the same m in both
arms. `B(μ0)` is the primary `B` from `decomposition.csv`. The paired changes
`delta_B` and `delta_(A+B)` subtract the primary per-pair series restricted to
the same 2,400 pairs (subset means `B(μ0) = −0.019167` and
`A(μ0)+B(μ0) = −0.030833`), not the full-sample 0.018462/−0.013718; the interval
is the paired contrast.

| Model | `B(m)` | 95% CI | `A(m)+B(m)` | 95% CI | `delta_B` | 95% CI | `delta_(A+B)` | 95% CI | resolution |
|---|---:|---|---:|---|---:|---|---:|---:|
| μ1 self-interested | −0.011667 | [−0.167500, 0.147510] | −0.110000 | [−0.247500, 0.029167] | 0.007500 | [−0.179583, 0.196250] | −0.079167 | [−0.224594, 0.067917] | 0.293522 |
| μ2 adversarial oracle | 0.070417 | [−0.084167, 0.224583] | −0.140833 | [−0.337083, 0.057083] | 0.089583 | [−0.090000, 0.264177] | −0.110000 | [−0.302917, 0.078333] | 0.281217 |

`model_bound = max_m max(|delta_B_ci_lo|, |delta_B_ci_hi|) = 0.264177` bounds the
hand-conditioning component only; the discard-null change is separately
`discard_null_bound = max_m max(|delta_(A+B)_ci_lo|, |delta_(A+B)_ci_hi|) =
0.302917`. `model_dependent = true`: μ1's `B` is negative while the full-sample
primary `B` is positive (a sign change); the paired `delta_B` against the
same-pair primary is 0.007500. The realised 80%-power `delta_B` resolution is
0.293522 at 2,400 pairs, so a smaller `B` change is unresolved, not absent; the
`A+B` bound is not separately powered. The decision census (1,000 hands,
stratified 500 dealer / 500 non-dealer) found argmax changes on 154 hands for μ1
(15.4%) and 195 for μ2 (19.5%), with mean per-deal EV losses of 0.037104 and
0.051926; the column `loss_per_game` averages 0.331340 and 0.463698. The census
is descriptive and has no pass/fail gate.

## Discard-loss census

Source: `summaries/discard_loss.csv`; 200 sampled deals, loss against the exact
uniform-model objective in points per deal.

| Level | Mean loss | Exactly right | Loss ≥ 0.05 | Max loss |
|---|---:|---:|---:|---:|
| `D_hand` | 0.364381 | 62.0% | 35.0% | 3.989987 |
| `D_add` | 0.011622 | 90.0% | 7.5% | 0.527009 |
| `D_rank` | 0.006599 | 92.0% | 5.0% | 0.290382 |
| `D_exact` | 0.000000 | 100.0% | 0.0% | 0.000000 |

## Pegging-state measurement

Source: `summaries/pegging_states.csv`; 400 sampled deals. Mean 445.64 states,
median 421.5, 95th percentile 758.2, maximum 1,524. The file stores only the
deterministic state counts; the stage wall time (0.203568 s for 400 deals, i.e.
about 0.509 ms per deal including sampling overhead) is in
`manifest.json["timings"]`, so the summary remains byte-identical across reruns.
The exhaustive legal rank-matchup enumeration gives maximum 2,229 states (spec
§4.3), so the per-deal state bound is not a sample artifact. Measured pegging
share of campaign core time is about 7.6%, below the 20% fallback threshold.

## Seat-role arm (descriptive)

Source: `summaries/seat_role.csv`. Focal player in seat 1 (first non-dealer),
`EX` minus `AG` on 2,400 pairs: **8.210000** points per game [7.789146,
8.640427]. This is in no family, has no decision rule and is not a test of a
role interaction. The confirmatory design measures seat 0 only.

## Validation

- Keep table: `Σ_K T(K) = 61,974,180`; mean over 12,994,800 (keep, starter)
  pairs is `60759/12740` exactly, and the histogram matches the published
  counts, including maximum 29.
- Martin reproduction (`make verify`, independent of the game path): over all
  20,358,520 six-card hands,
  `7,767,205,480 / 936,491,920 = 8.293937528046…`, i.e. **8.293938** at six
  decimals, matching Martin's 8.2939. This is a different estimand and is not
  the headline.
- P7 erratum: the fixture `6,7,8,10` is asserted as `[0,0,3,2]`, not
  `[0,0,0,2]`. The 6-7-8 suffix is a three-card run; the 31 then scores 2.
  `tests/test_pegging.py::test_31_no_last_card` carries the corrected array.
- Hand fixtures: the 13 hand-derived scores in spec §9.1 pass, including 29,
  24, the four-card crib flush scoring zero and nobs in the crib.

## Robustness battery

| ID | Check | Result | Verdict |
|---|---|---|---|
| R1 | independent odd/even seed split | **not run**; no odd/even summary exists | deviation, see below |
| R2 | alternative metrics | win rate 0.913269 [0.908846, 0.917566]; margin 24.736026; component-level win rates not produced | agrees on sign for `T`; partial |
| R2′ | scripted vs adaptive greedy | **not run**; no `AG_script` summary | deviation |
| R3 | own-points vs net-differential pegging | **not run**; no alternative-objective summary | deviation |
| R4 | crib model | `B(μ1)` sign change vs the full-sample primary; `B(μ2)` same sign; `B` bound 0.264177; `A+B` bound 0.302917; `delta_B` resolution 0.293522 | dependence not excluded; bounded |
| R5 | PIMC | gap (clairvoyant minus PIMC) 2.875500, replicate envelope [2.450000, 3.316000]; implied PIMC pegging 3.146679; replicate difference 0.099 | agrees; inflation not "substantial" by H6 |
| R6 | determinism | 1 vs 4 workers on 300 pairs and a `state_deals > 0` run: identical SHA-256 for summaries and figures; no timing column is stored in a summary | agrees |

## Deviations from the spec and their effect

1. **R1, R2′ and R3 were not run.** The committed summaries contain no
   odd/even contrast, no `AG_script` cell and no own-points cell. Effect: the
   headline has not been shown to survive an independent seed split, a fixed
   play order, or the alternative pegging objective. The paired design, model
   arm, PIMC arm and determinism test remain. This is reported in the README,
   ARTICLE §6 and §7; no weaker substitute claim is made.
2. **PIMC arm size.** Spec §4.5 asks for 2,000 games per replicate (4,000
   total). The implementation plays 1,000 pairs × 3 games (one shared
   clairvoyant `AX` game plus two PIMC replicates) = 3,000 games. Each replicate
   pairs 1,000 PIMC games with the same 1,000 clairvoyant games. Effect: the
   gap is estimated on 1,000 pairs rather than 2,000; the interval already
   reflects that, and the shared reference makes the replicate difference a
   pure PIMC-noise contrast. The H6 decision is unaffected (lower bound 2.450
   < 3.011).
3. **Bootstrap seed derivation.** Spec §5.2(b) says
   `SeedSequence(20261129).spawn(99)`; the implementation passes the integer
   `20261129` as the numpy seed. The seed is fixed and deterministic, but the
   exact stream differs from the spec text. Effect on the estimand: none; the
   intervals are a different set of valid paired resamples, not a different
   quantity. Reported rather than changed after the run.
4. **Model-arm game count.** Spec §4.6 describes five games per pair including
   `AG`; the manifest records four played model games per pair and reuses the
   `AG` scores already computed in the main campaign on the same pairs. Effect:
   none on the contrast (same pairs, same `AG` stream), and the manifest states
   `ag_base = "main_campaign"`.
5. **Runtime.** The full campaign finished in 563.78 s, faster than the 620 s
   planning estimate; the smoke path in 14.48 s, faster than the 126 s plan.
   No cap was exceeded, so no fallback was triggered.
6. **`n_games` in the manifest** is 109,200 = 15,600 × 7 (main campaign only).
   The auxiliary arms add 17,400 games (3,000 + 9,600 + 4,800), for 126,600
   evaluated games. The manifest's per-arm blocks give the arm counts.
7. **Census stratification.** Spec §4.6 asks for 1,000 hands stratified 500
   dealer / 500 non-dealer *by rank composition*. The implementation alternates
   the role by hand id (exactly 500/500), but the six-card hands themselves are
   uniform draws, not stratified by rank composition. Effect: the census is a
   descriptive decision-level check with no pass/fail gate; its argmax shares
   are estimates over random hands, not a rank-stratified design. The game-level
   model arm, which carries the bound, is unaffected.
8. **Discard-loss census size.** The loss table uses 200 sampled deals
   (`_loss_rows` caps at 200), not the 1,000 hands of the decision census. The
   figure and table are labelled with 200; no inferential claim is attached.

## Traceability

Every number in `README.md` and `ARTICLE.md` is produced by one of the commands
above and appears in a committed summary. The `A + B` interval is a paired
percentile bootstrap over the 15,600 per-pair `EG − AG` integer scores in
`summaries/a_plus_b_pairs.csv`; `headline.json` stores the value, both interval
ends, the seed `20261129` and the 10,000-resample count, and `make verify`
recomputes the interval from that file. `decomposition.csv` carries an `A+B`
row. The implied PIMC values are arithmetic on `C`, `T` and the committed gap.
This table is the authority; `tests/test_docs.py` also checks that the headline
literals in the prose match the committed summary.

| Claim | Value as written | Source | Command |
|---|---|---|---|
| headline primary result `A + B` | −0.013718, CI [−0.065897, 0.038591] | `headline.json:A_plus_B*`; `decomposition.csv:A+B`; `a_plus_b_pairs.csv` | `make full`, `make verify` |
| headline `T` | 6.008462, CI [5.866599, 6.151096] | `headline.json:T,T_ci_lo,T_ci_hi`; `decomposition.csv` | `make full` |
| `A` | −0.032179, CI [−0.081603, 0.020580] | `decomposition.csv:A` | `make full` |
| `B` | 0.018462, CI [−0.027694, 0.063784] | `decomposition.csv:B`; adjusted in `comparisons.csv` | `make full` |
| `C` | 6.022179, CI [5.883200, 6.166667] | `decomposition.csv:C`; adjusted in `comparisons.csv` | `make full` |
| `A + B` | −0.013718, CI [−0.065897, 0.038591] | `headline.json:A_plus_B,ci_*`; `a_plus_b_pairs.csv` | `make verify` |
| `I` | −0.010449, CI [−0.055518, 0.035260] | `decomposition.csv:I` | `make full` |
| `C/T` | 1.002283, CI [0.993589, 1.011053] | `headline.json:share_C*`; `decomposition.csv` | `make full` |
| n pairs / games | 15,600 / 109,200 | `manifest.json:n_pairs,n_games`; `headline.json` | `make full` |
| cell means | see table above | `cells.csv` | `make full` |
| win rate | 0.913269 [0.908846, 0.917566] | `headline.json:win_rate_T*` | `make full` |
| margin | 24.736026 | `headline.json:margin_T` | `make full` |
| PIMC gap (clairvoyant minus PIMC, not PIMC gain) | 2.875500; replicate envelope [2.450000, 3.316000] | `headline.json:pimc_gap*`; `pimc.csv` | `make full` |
| PIMC pegging, implied | 3.146679 | `C − pimc_gap`; no interval stored | arithmetic |
| PIMC total gain, implied | 3.132962 | `T − pimc_gap`; no interval stored | arithmetic |
| PIMC replicates | 2.826, 2.925; acceptance 12.70% | `pimc.csv` | `make full` |
| model `B(m)`, `delta_B`, `delta_(A+B)`, resolution | see model table | `model_arm.csv` | `make full` |
| model bound, `B` only | 0.264177 | `headline.json:model_bound`; max of `model_arm.csv:delta_B_ci_lo/hi` | `make full` |
| model bound, discard null `A+B` | 0.302917 | `headline.json:discard_null_bound`; max of `model_arm.csv:delta_discard_ci_lo/hi` | `make full` |
| model resolution | 0.293522 | `headline.json:model_resolution`; `model_arm.csv:resolution` | `make full` |
| census changes | 154/1,000, 195/1,000 | `crib_model_sensitivity.csv` | `make full` |
| discard loss | see table | `discard_loss.csv` | `make full` |
| pegging states | mean 445.64, max 1,524; 2,229 exhaustive | `pegging_states.csv`; spec §4.3 | `make full` |
| seat role | 8.210000 [7.789146, 8.640427] | `seat_role.csv`; `headline.json:seat_role_*` | `make full` |
| MDEs | 0.206468, 0.071688, 0.226625 | `headline.json:mde_*` | `make full` |
| SDs | 9.204728, 2.904253, 9.181072 | `headline.json:sigma_*` | `make full` |
| Martin value | 8.293938 | `scripts/verify_prior_result.py` exact fraction | `make verify` |
| P7 fixture | `[0,0,3,2]` | `tests/test_pegging.py` | `make test` |
| timings | see stage table | `manifest.json:timings` | `make full` |
| determinism | identical hashes | test output | `make test` |
