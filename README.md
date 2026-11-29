# cribbage-exact-crib-value

Exact crib valuation and exact best-response pegging against the documented
`D_add + P_greedy` human baseline on shared paired deals. This is **not**
perfect cribbage: the exact policy is clairvoyant in pegging and conditional on
one declared crib model.

On `{{N}}` shared paired deals against `D_add + P_greedy`, switching to an
exact, uniform-model, clairvoyant crib evaluator plus exact best-response
pegging gains `{{T}}` points per game (95% CI `[{{T_LO}}, {{T_HI}}]`). The total
includes pegging: `{{A}}` is the table/model change, `{{B}}` is crib hand
conditioning (`{{B_LO}}` to `{{B_HI}}`), and `{{C}}` is exact pegging (`{{C_LO}}`
to `{{C_HI}}`); the discard-only gain is `{{A_PLUS_B}}`. Crib-model dependence is
bounded at `{{MODEL_BOUND}}` points per game, not excluded.

![Decomposition](artifacts/smoke/figures/fig02_decomposition.png)

## Reproduce

```sh
make setup
make test
make smoke     # <= 3 min on one core; writes artifacts/smoke/
make verify
make full      # controller only
```

The smoke artifacts are schema checks and are never quoted as findings. The
full campaign is run by the controller after Phase A.

## Limitations

The claim is the exact crib value and pegging change against a named baseline
under one declared crib model, not perfect cribbage. Pegging is clairvoyant; the
PIMC arm prices that assumption. Score-state-dependent play, equilibrium
pegging, muggins, skunk stakes and matches are out of scope.
