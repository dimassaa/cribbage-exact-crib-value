# Method, rules and modelling choices

This file records every choice fixed by SPEC §3 and §4, with the cost if the
choice is wrong. It is deliberately normative: an implementer should not need an
external rule source to read the code.

## Rules

- 52 cards, ranks A(1) … K(13), four suits. Count value `min(rank, 10)`; runs use
  full ranks; aces low only.
- Deal six cards to each player one at a time, seat 0 first; each discards two
  face down; the starter is the first card of the remaining 40-card stock, so it
  is never among the 12 dealt cards. Seat 0 deals first and the deal alternates.
  ACC 2025 rule 1.5.b starts distribution with the pone; the declared variant
  starts with seat 0. Under a uniform shuffle the distribution of the two hands
  is unchanged, so this is a convention, not a bias.
- Show order is normative (ACC 1.5.f): non-dealer hand, dealer hand, dealer crib,
  with the 121 check after every single award. The game ends the instant a total
  reaches 121; no later award is made.
- Hand/crib scoring: fifteen 2 per subset; pairs `n(n−1)`; only the longest run,
  multiplied by rank multiplicities; hand flush 4 plus 1 for a matching starter;
  crib flush only when all five cards match; nobs 1 in hand or crib; heels 2 to
  the dealer, awarded before the play.
- Pegging: must play if a card keeps the count ≤ 31; 15 and 31 score 2; pairs
  score `2·C(k,2)`; the longest suffix run of length ≥ 3 scores its length; the
  go/last-card point is 1 and is never combined with 31.

## Discard levels

`U(H,K) = (1/46)·Σ_{s∉H} score5(K∪{s})`, computed exactly through the keep table
and the conditioning lemma. `C(d,H)` is the exact uniform-model crib expectation
of §3.6. `S(a,b)` is Schell's published table. `T_μ(a,b)` is the rank-only table
implied by a model.

| Level | Objective | Role |
|---|---|---|
| `D_hand` | `argmax U` | Martin control |
| `D_add` | `argmax [U + σ·S(ranks(d))]` | human baseline |
| `D_rank` | `argmax [U + σ·T_μ(ranks(d))]` | table/model change |
| `D_exact` | `argmax [U + σ·C(d,H)]` | exact conditional crib term |

σ = +1 for the dealer, −1 for the non-dealer. Ties break to the lexicographically
smallest keep by (rank, suit). `D_star` uses the star classes only in the
decision-level loss analysis.

## Crib expectation and models

Under the uniform model the three scored cards outside our discard are a uniform
three-subset of the 46 unseen cards, and the starter is uniform over those 46.
The closed form splits into a 455-entry rank part plus disjoint flush and nobs
terms. The nobs denominator is 45, and when the Jack is in our discard the
numerator is the pool's suit count, not 13 minus our suit count.

The self-interested model applies `D_add` to the opponent's own six cards with
their own role sign. The adversarial-oracle model sees our discard and minimises
the crib score; it is labelled a bound and never used to claim human behaviour.
Both alternatives are Monte Carlo with common random numbers across the 15
candidate discards. The committed table file records M and seed.

Cost if the crib model is wrong: `A` and `B` are model-conditional, so the
headline is a bound under the sensitivity arm, not a model-free truth. The
1,000-hand census reports the argmax-change share; it is descriptive, not a
pass/fail gate.

## Pegging

`P_greedy` maximises the points of the single card, ties by lowest rank then
suit. `P_exact` is the exact best response to that fixed opponent policy, not a
minimax value. The solver state is
`(focal_hand, opponent_hand, count, history_suffix, last, turn)`; history is
truncated to seven ranks because 1+…+8 = 36 > 31. Suits are irrelevant during
the play. The opponent turn follows greedy; the focal turn maximises its net
pegging differential. A pass is legal only when no card fits. After a 31 the
count resets and the opponent of the player who made 31 leads; after a go the
last player scores 1 and the opponent of that player leads the fresh phase.

Cost if wrong: `P_exact` is clairvoyant, so `C` is an upper bound on attainable
pegging skill. The PIMC arm measures the inflation; H6 decides the abstract's
pegging value. It is not an equilibrium value.

## Exact enumeration

`T(K)` is built from 13 rank-table lookups per four-rank multiset plus closed-form
flush and nobs corrections. The four-card hand flush contributes 4 against every
starter and 1 more when the starter matches the suit. The nobs correction is
`13 − s_t(K)` when the keep holds `J_t`. These corrections reproduce the
published 12,994,800-hand histogram exactly.

`U(H,K) = (T(K) − score5(K,d₁) − score5(K,d₂))/46` is exact by the conditioning
lemma. The prior-result path uses the same identity but never touches the game
loop.

## Statistics

The estimator is the mean of per-pair contrasts. Intervals are joint paired
percentile bootstrap intervals over pair indices; family P uses coverage
`1 − α/2`. Proportions on independent units use Wilson; pair-level win rates use
a cluster bootstrap. McNemar is exact. Shares are recomputed inside each
resample. No bare p-values and no "significant" claim from an interval crossing
zero.

## Out of scope and cost

- Score-state-dependent play: every gap is a lower bound on true perfect play;
  the cost is not quantified.
- Equilibrium pegging: `C` is a ceteris-paribus best-response gain, not an
  equilibrium gain.
- Muggins, skunk/lurch, best-of-three, five-card and multi-player variants: no
  cost for the declared estimand.
- A crib model fitted to real play: no network or proprietary logs; μ₁ is the
  closest legal proxy and μ₂ bounds the worst case.
