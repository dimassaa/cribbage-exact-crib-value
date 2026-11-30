# The price of an exact crib evaluation and exact pegging against a human cribbage baseline

## Abstract

On **15,600** shared paired deals (**109,200** games) against the documented
`D_add + P_greedy` human baseline, replacing Schell's static crib table and
greedy pegging with an exact uniform-model crib evaluator and exact
best-response pegging does **not** measurably improve play: the
discard-only gain is `A + B = −0.013718` points per game (95% CI
[−0.065897, 0.038591]). The measured gain is a pegging gain. The exact
decomposition is `T = A + B + C`: table/model change `A` is −0.03 points per
game ([−0.08, 0.02]), crib hand conditioning `B` is 0.02 ([−0.03, 0.06]),
pegging `C` is 6.02 ([5.88, 6.17]), and the total is `T = 6.01` ([5.87, 6.15]).
The exact pegging policy is **clairvoyant** — it sees the opponent's remaining
cards — so `C` is an upper bound on legally informed play. A PIMC arm that uses
only public information and the declared model measures a
**clairvoyant-minus-PIMC gap** of 2.88 points per game (the two replicate 95%
intervals span [2.45, 3.32]); that is the amount by which clairvoyance beats
PIMC, **not** PIMC's gain over the baseline. Subtracting the gap from `C` implies a PIMC pegging gain of about
3.15 points per game (no separate interval is stored), and a total PIMC gain
over the baseline of about 3.13 after the −0.01 discard term. Crib-model
dependence is bounded at 0.289594 points per game, not excluded, and the
sensitivity arm resolves only changes of 0.63 or more, so smaller dependence is
unresolved, not ruled out. The result is a paired measurement against one fixed
opponent, one seat and one crib model, not perfect cribbage.

## 1. Introduction

Cribbage players have had static discard tables for decades. Schell's tables
give a value for every pair of ranks, separately for one's own crib and the
opponent's, distilled from recorded play and earlier charts. They answer a
rank-only question: what is a discard pair worth on average, ignoring the other
four cards? An exact evaluator can answer the conditional question: given this
six-card hand, what is the expected crib score of this discard under a stated
model of the opponent's discard? Pegging is a separate decision problem, and a
player who computes a best response to a fixed opponent might gain more there.

The question is therefore not "how good is perfect cribbage" but "how many
points per game does an exact crib evaluation plus exact pegging buy against a
named baseline, and where does the gain come from?" Every documented human
heuristic in this family maximises the exact 46-starter hand expectation and
differs only in the crib term. Once that term is exact in both arms, the
discard comparison isolates the crib term.

The paper contributes an exact keep table over all 270,725 four-card keeps with
a conditioning lemma that makes each (hand, keep) a constant-time lookup; an
exact crib expectation under a declared uniform model, split into a rank part
and two suit corrections; an exact pegging best response with measured state
counts; a paired total with an exact three-way additive decomposition on one
shared deal set; a PIMC measurement that prices clairvoyance; and a scorer
validated against the published 12,994,800-hand distribution and Martin's
8.293938. The negative results are part of the contribution: at this n, neither
discard component is distinguishable from zero, and the gain is pegging.

## 2. Related work

Martin (2000) computed the exact expected value of the best four-card keep for
hand expectation alone over all C(52,6) hands. His 8.2939 is an upper bound for
that objective; he also bounds the dealer's hand and the crib, and states that
the crib bounds use 48 starters rather than 46 and are not exact. That work has
no crib decision, pegging, game or points-per-game number. Our scorer reproduces
his 8.293938 as validation, not as the headline.

Kendall and Shaw (2003) evolved a discard strategy against a commercial
program; the learned component is the discard, pegging is fixed, and the
evaluation is against one program. Kelly (2017) implemented full two-player
cribbage with several Monte Carlo tree search variants and reported that with
random play the first dealer won 60% of one million games; that is a
sampling-based agent comparison, not an exact table or per-phase decomposition.
Schell (2002) published the static 91-entry matrices used here as the baseline;
they are rank-pair averages with no hand conditioning or game-level effect size.

The rules come from the American Cribbage Congress tournament rules (2025):
show order, discard procedure, nobs in the crib, a four-card crib flush scoring
zero, and the cap at 31. Pagat's six-card page supplies the counting and pegging
examples used as fixtures. MathWorld supplies the distribution of all 12,994,800
five-card scores and the expectation 60759/12740, which our keep table
reproduces exactly. Puterman (1994) supplies the expected-total-reward framing:
the pegging solver is an exact best response to a declared opponent, not an
equilibrium.

The gap is specific: none of these sources gives a paired, game-level,
points-per-game price of replacing a published static crib table with an exact
conditional crib evaluation, split into the three components with intervals.

## 3. Rules and model

The variant is two-player, six-card cribbage to 121, one game at a time. Each
player receives six cards; each discards two face down; the starter is the first
card of the remaining 40-card stock, so it is never among the 12 dealt cards.
Seat 0 deals first and the deal alternates; the crib belongs to the dealer.

The show order is normative: non-dealer's hand, dealer's hand, dealer's crib,
with the 121 check after every award. The game ends the instant a player reaches
121; no later card or award is made. Scoring follows the ACC chart: fifteens per
subset; pairs score `n(n−1)`; only the longest run scores, multiplied by rank
multiplicities; a hand flush is 4 plus 1 for a matching starter; a crib flush
needs all five cards; nobs scores 1 in hand or crib; heels gives the dealer 2.
During the play a player must play if a card keeps the count at or below 31; 15
and 31 score 2; pairs score `2·C(k,2)`; the longest suffix run of length at least
3 scores its length; the go/last-card point is 1 and is never added to a 31.

The treatment has two policy dimensions. The discard ladder has four levels.
`D_hand` maximises the exact hand expectation `U(H,K)` and is Martin's control.
`D_add` maximises `U(H,K) + σ·S(ranks(d))`, where `S` is Schell's table and σ =
+1 for the dealer and −1 for the non-dealer; this is the human baseline.
`D_rank` replaces `S` with the rank-only table implied by the declared crib
model. `D_exact` maximises `U(H,K) + σ·C(d,H)`, where `C` is the exact
conditional crib expectation under that model. Ties break to the
lexicographically smallest keep by rank and suit. Pegging is either
`P_greedy`, which maximises the points of the single card, or `P_exact`, the
exact best response to the greedy opponent by backward induction. The opponent
is `D_add + P_greedy` in every arm.

The crib expectation is the only modelled object. Under the uniform model the
opponent discards uniformly from six unseen cards, so the three crib cards
outside our discard are a uniform three-subset of the 46 unseen cards and the
starter is uniform over those 46. The expectation splits into a 455-entry rank
part plus five-card flush and nobs terms, both closed forms over suits; it is
exact for the declared model. The alternatives are a self-interested opponent
applying `D_add` to their own hand with their own role sign, which is legal, and
an adversarial oracle that sees our discard and minimises the crib score, which
is a bound and is labelled as such.

The exact policy is exact within three boundaries: the declared crib model, the
fixed opponent policy, and a clairvoyant pegging information set. `P_exact` sees
both hands; a human does not. `C` is therefore an upper bound on legally
informed pegging play, and it is a best response to a fixed opponent rather
than an equilibrium. The paper does not call the policy perfect cribbage, and
it does not describe `T` as discard-only, because `T` includes `C`.

## 4. Method

The unit is the deal-stream pair index. One shared set of 15,600 pair indices
seeds one shuffle, starter and rotation per pair, and every arm is evaluated on
the same indices. Within a pair the focal player always occupies seat 0 against
the same opponent, so all arms share the dealt cards, starter sequence and
dealer rotation. Only the policy's choices differ.

Seven cells are played per pair: `AG` (`D_add + P_greedy`, baseline), `AX`
(`D_add` with exact pegging), `RG` (`D_rank + P_greedy`), `RX` (`D_rank` with
exact pegging), `EG` (`D_exact + P_greedy`), `EX` (`D_exact + P_exact`), and
`HG` (`D_hand + P_greedy`, control). The per-pair statistic is the focal final
score. The contrasts are `T = y[EX] − y[AG]`, `A = y[RG] − y[AG]`,
`B = y[EG] − y[RG]`, and `C = y[EX] − y[EG]`. The identity `T = A + B + C`
holds per pair, hence in every mean and resample; it is not fitted. The
non-additivity diagnostic is `I = (y[EX] − y[EG]) − (y[RX] − y[RG])`; it is in
no family.

Sample size was fixed before the campaign. Planning SDs of 10.0, 6.0 and 8.0
points per paired game for `T`, `B` and `C`, with 80% power and the appropriate
critical values, give 12,600, 15,600 and 15,600 pairs; the maximum, 15,600
pairs (109,200 games), was frozen. Realised paired SDs are smaller: 9.205,
2.904 and 9.181. The 80%-power MDEs are 0.206, 0.072 and 0.227 points per game.
Those are the precisions at which the paper can speak; anything smaller is
unresolved, not zero.

Estimation is the mean per-pair contrast. Intervals are joint paired percentile
bootstrap intervals over pair indices, 10,000 resamples, seeded from the master
seed, so one resample yields every cell mean and contrast coherently. Family T
contains only the headline and uses the 95% interval. Family P contains `B` and
`C`; its decision interval has coverage `1 − α/2` (z = 2.24140), and the raw
interval is printed beside it. Shares are recomputed inside each resample. Win
rates are cluster bootstrap intervals over pairs. No bare p-values are
reported.

The preregistration was committed before the campaign and its SHA is in the
manifest; it fixes the cells, levels, models, tie-break, tables, families,
tolerances and n. There is no optional stopping, and no pair, deal, game or
hand was dropped as an outlier. Three preregistered robustness checks — the
odd/even seed split, the scripted greedy check and the alternative pegging
objective — were not run; Results and Threats say so.

## 5. Results

Exact crib/discard modelling does **not** measurably improve play over the
baseline: `A + B = −0.013718` points per game, 95% CI [−0.065897, 0.038591], on
15,600 paired deals. The measured gain is a pegging gain: the exact
best-response policy's `C = 6.022179` [5.883200, 6.166667] is clairvoyant and
therefore an upper bound, while the legally informed PIMC policy implies a
pegging gain of about 3.147. The total is `T = A + B + C = 6.008462`
[5.866599, 6.151096], `d_z = 0.653`. The focal win rate in `EX` against `AG` is
91.33% [90.88%, 91.76%], and the mean head-to-head margin is 24.736 points per
game (a point estimate; no interval is stored). Table 1 gives the decomposition.

| Quantity | Estimate | 95% CI | n |
|---|---:|---|---|
| `A + B` discard-only | −0.013718 | [−0.065897, 0.038591] | 15,600 pairs |
| `A` table/model change | −0.032179 | [−0.081603, 0.020580] | 15,600 pairs |
| `B` hand conditioning | 0.018462 | [−0.027694, 0.063784] | 15,600 pairs |
| `C` pegging (clairvoyant) | 6.022179 | [5.883200, 6.166667] | 15,600 pairs |
| `C` under PIMC (implied `C − gap`) | 3.146679 | — | derived |
| `T` total | 6.008462 | [5.866599, 6.151096] | 15,600 pairs |
| `I` non-additivity | −0.010449 | [−0.055518, 0.035260] | 15,600 pairs |
| `C / T` | 1.002283 | [0.993589, 1.011053] | 15,600 pairs |

*Table 1.* Points per game and paired 95% bootstrap intervals; the estimator is
the mean per-pair contrast. `T = A + B + C` holds exactly in every resample.

The discard null is conditional on the declared uniform crib model. The
sensitivity arm bounds the observed model dependence at 0.289594 points per
game, but at 2,400 pairs it resolves only a model-induced change of 0.63 points
per game or larger; smaller dependence is unresolved, not excluded.

Two of the three components are null results. The table/model change `A` is
−0.032, interval [−0.082, 0.021]: replacing Schell's empirical rank-pair values
with the uniform-model rank table does not measurably change the score at this
n. Hand conditioning `B` is 0.018, interval [−0.028, 0.064]; the family-P
adjusted interval is [−0.035, 0.070]. The discard-only gain is −0.014
[−0.066, 0.039]. The pegging component `C` is 6.022 [5.883, 6.167], adjusted
[5.861, 6.185], and it accounts for essentially the whole total: the pegging
share is 100.2% [99.4%, 101.1%]. The non-additivity diagnostic `I` is −0.010
[−0.056, 0.035],
so the additive split is not contradicted by the fourth cell.

The seven cell means show the same pattern. The greedy cells `AG`, `RG`, `EG`
and `HG` score 114.124 [113.959, 114.289], 114.092 [113.925, 114.259], 114.111
[113.941, 114.276] and 113.061 [112.883, 113.234]; the exact-pegging cells `AX`,
`RX` and `EX` score 120.133, 120.125 and 120.133, with intervals about ±0.06.
The discard ladder moves the mean by tenths of a point; pegging moves it by
about six.

At the decision level, the 200-deal loss census locates the discard policies
against the exact uniform-model objective. `D_exact` is exactly right by
construction. `D_add` is exactly right on 90.0% of deals, loses at least 0.05 on
7.5%, and loses 0.0116 per deal. `D_rank` is exactly right on 92.0%, loses at
least 0.05 on 5.0%, and loses 0.0066. `D_hand` is exactly right on 62.0%, loses
at least 0.05 on 35.0%, and loses 0.3644. Schell's table and the uniform rank
table are already close to the exact choice on most hands, which is why the
game-level discard components are small.

Over 400 sampled deals the pegging solver has mean 445.6 states and a 2,229
state exhaustive maximum; pegging is about 7.6% of campaign core time.

The PIMC arm prices clairvoyance. With discard fixed at `D_add`, one shared
clairvoyant `AX` game and two PIMC replicates per pair, the **clairvoyant-minus-PIMC
gap** is 2.876 points per game [2.450, 3.316]; this is not the PIMC gain over
the baseline. Replicate estimates are 2.826 and 2.925, with mean posterior
acceptance 12.70%. The lower bound (2.450) does not exceed half of `C` (3.011),
so the preregistered rule does not label the pegging component "substantially
inflated"; the paper reports `C` as an upper bound and the implied PIMC value
(3.147 pegging, 3.133 total over the baseline) alongside it.

The crib-model arm re-runs the conditioning contrast under two models with the
same model in both arms. Under self-interested μ1, `B` is −0.127 [−0.282, 0.025]
and the change from primary `B` is −0.108 [−0.290, 0.071], a sign change. Under
adversarial oracle μ2, `B` is 0.073 [−0.079, 0.225] and the change is 0.093
[−0.085, 0.268]. The largest absolute interval end is **0.289594** points per
game, the reported dependence bound. The arm resolves changes of 0.63 at 2,400
pairs, so smaller model-induced changes are unresolved. The census adds that
the chosen discard changes on 154 of 1,000 hands under μ1 and 195 of 1,000
under μ2, with mean per-deal losses of 0.037 and 0.052. A model can move
decisions without moving the game-level component beyond this arm's resolution;
hence "bounded, not excluded".

The validation is separate from the headline. The keep table sums to 61,974,180
and its mean over 12,994,800 (keep, starter) pairs is 60759/12740 exactly,
matching the published histogram. The independent prior-result path evaluates
all 20,358,520 hands and returns 7,767,205,480 / 936,491,920 = 8.293937528046…,
i.e. 8.293938 at six decimals, matching Martin's 8.2939. The P7 pegging fixture
is the rules-correct array: `6,7,8,10` scores `[0,0,3,2]`, not `[0,0,0,2]`,
because the 6-7-8 suffix is a three-card run before the 31. Martin's bound is a
different estimand and is not quoted as the result.

![Total gap](artifacts/figures/fig01_total_gap.png)

*Figure 1.* Total gap `T` in points per game with its 95% interval, shown
against the MDE at n = 15,600 pairs.

![Decomposition](artifacts/figures/fig02_decomposition.png)

*Figure 2.* `T` split into `A`, `B` and `C`, with 95% intervals; n = 15,600
paired deals. `A + B` is the discard-only gain.

![Loss distribution](artifacts/figures/fig03_loss_distribution.png)

*Figure 3.* ECDF of per-deal discard loss by policy level over 200 sampled
deals; the exact level is zero by construction.

![Keep EV surface](artifacts/figures/fig04_keep_ev_surface.png)

*Figure 4.* Mean hand expectation for keeps whose two lowest ranks are (a,b),
pooled over all hands; no interval.

![Crib model](artifacts/figures/fig05_crib_model.png)

*Figure 5.* How often the selected discard changes when the crib model changes,
on 1,000 sampled hands, with per-deal loss converted to points per game.

![Pegging](artifacts/figures/fig06_pegging.png)

*Figure 6.* Pegging points per deal under greedy, exact and PIMC pegging, with
95% intervals; the clairvoyance gap is shown beside component `C`.

![Explorer fallback](artifacts/figures/fig07_explorer_fallback.png)

*Figure 7.* Static fallback for the interactive explorer: the 15 keep/discard
rows for one documented hand, with model id and role sign.

## 6. Robustness

Four checks were executed and three were not. The executed checks agree within
their stated resolution, with the model caveat.

R2, alternative metrics, agrees on sign: win rate for `T` is 91.33% [90.88%,
91.76%] and mean margin is 24.736 points per game. Component-level win rates
were not produced, so this covers `T` only.

R4, the crib-model check, is the primary robustness result. It does not agree
that the model is irrelevant. Under μ1 the conditioning component changes sign;
under μ2 it does not, but the interval is wide. The observed dependence is
bounded at 0.289594 points per game, but the arm can resolve only a
model-induced change of 0.63 points per game or larger; anything smaller is
unresolved, not ruled out. The paper therefore reports a bound and an
unresolved region rather than a claim that the result is insensitive to the
model. The model-matched construction means the contrast cannot be produced by
choosing different models in the two arms.

R5, the PIMC check, agrees that clairvoyance inflates the pegging component but
not by more than half of `C`: the clairvoyant-minus-PIMC gap is 2.876, with
replicate 95% intervals spanning [2.450, 3.316], below the 3.011 threshold.
This is the gap between clairvoyant and PIMC play, not PIMC's gain over the
baseline; the implied PIMC pegging gain
is 3.147 (`C` minus the gap), and the implied total PIMC gain over the baseline
is 3.133 (`T` minus the gap). The replicates differ by 0.099, inside the
intervals, so the noise rule does not fire.

R6, determinism, agrees. The 300-pair subset with 1 and 4 workers produces
identical SHA-256 hashes for every summary and figure, because each worker
writes into a fixed-index slot by pair id.

R1 (odd/even seed split), R2′ (scripted versus adaptive greedy) and R3
(own-points versus net-differential pegging) were not run. The summaries
contain no odd/even contrast, no `AG_script` cell and no alternative-objective
cell. This is a deviation from the preregistered battery. Its effect is that
the headline has not been shown to survive an independent seed split, a fixed
play order, or the alternative pegging objective.

## 7. Threats to validity

The strongest objection is clairvoyance. The exact pegging policy sees the
opponent's remaining cards, which a human cannot. `C` is an upper bound on
legally informed pegging play, and `T` inherits that bound. The PIMC arm
measures a clairvoyant-minus-PIMC gap of 2.876, with replicate 95% intervals
spanning [2.450, 3.316], which is large; that gap is not PIMC's gain over the
baseline. The implied PIMC pegging gain is
3.147 and the implied total PIMC gain over the baseline is 3.133. The reported
quantity is the value of exact play within the declared information set, not a
human-attainable gain. The component is also a best response to one fixed
greedy opponent, not an equilibrium value.

The second objection is the crib model. The uniform model is an assumption no
human satisfies; the self-interested model is the closest legal proxy and the
adversarial oracle is a bound, but neither is a fit to real play. The game-level
arm bounds observed dependence at 0.289594 while resolving only 0.63, so a
smaller dependence is unresolved, not excluded.

The third objection is scope. The opponent is always `D_add + P_greedy`; the
focal player is always first dealer in the confirmatory design; play does not
condition on the score; matches, muggins and skunk stakes are out of scope. The
seat-role arm suggests a larger effect as first non-dealer (8.210 [7.789,
8.640]), but it is descriptive and not powered as a test. Score-state play
could only raise the value of exact play, so the gaps are lower bounds there.

The game stops at 121, which attenuates mean score differences near the
ceiling; win rate and margin are reported for that reason, with a cluster
bootstrap over pairs. The campaign ran on one 12-core machine, so timings are
not a portability claim. Finally, three preregistered checks were not run.
None of these reverses the headline, but each bounds what it means.

## 8. Reproducibility

One command regenerates every summary and figure from committed inputs:
`make full` (15,600 pairs, 12 workers, 534.9 s = 8.9 min on the reference
machine). `make smoke` runs the same path at 150 pairs on one core in 14.7 s
and is a schema and reproducibility check, never a source of findings.
`make verify` recomputes `T`, `A`, `B`, `C`, `I` and the identity from the
committed cell means and re-runs the prior-result check over all 20,358,520
hands. `make test` runs the fast suite, including the headline regression,
figure provenance, documentation checks, the anti-artefact test and
worker-count invariance.

`artifacts/manifest.json` records the master seed, preregistration SHA, software
versions, cell definitions, config digest, table digests and stage timings.
`artifacts/summaries/` holds every number quoted here, `artifacts/figures/` the
seven 300 dpi figures, and `artifacts/reports/` the static report and explorer.
The keep and model tables are regenerated and hashed every run. The raw
per-game log is gitignored; the manifest that regenerates it is committed.

## 9. Conclusion

The paper establishes that exact crib/discard modelling does not measurably
improve play over a published static crib table at 15,600 paired deals: the
discard-only gain is `A + B = −0.014` points per game, 95% CI [−0.066, 0.039].
The measured gain is a pegging gain. The split is table/model change −0.032,
hand conditioning 0.018, pegging 6.022, discard-only −0.014, summing to
`T = 6.008` [5.867, 6.151]. Exact pegging is clairvoyant, so its 6.022 is an
upper bound; the legally informed PIMC policy implies a pegging gain of about
3.147 and a total gain over the baseline of about 3.133.

It does not establish the value of perfect cribbage, legally informed pegging
skill, an equilibrium pegging value, or a model-free discard effect. Exact
pegging is clairvoyant, so the total is an upper bound on that dimension;
crib-model dependence is bounded at 0.289594 but not excluded, and the arm
resolves only 0.63; three preregistered checks were not run. Those are the
boundaries of the claim, and they are part of the result.
