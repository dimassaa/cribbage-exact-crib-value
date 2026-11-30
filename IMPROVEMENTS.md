# Deferred improvements

Tracked items that are intentionally outside the current stage. None is silently
dropped.

1. **Model-table Monte Carlo draws — resolved 2026-11-30.** The committed
   `model_tables.json` was regenerated at SPEC §3.6's M = 20,000 for both μ1 and
   μ2 (previously 2,000/200). The offline build took 256.07 s + 333.05 s on this
   machine, so `make full` loads and hashes the tables rather than rebuilding
   them; `manifest.json` now records their M and seed. The model arm and its
   bound were rebuilt from the new tables. Residual note: the offline build is
   about 10 minutes, so it is a deliberate pre-campaign step, not part of the
   15-minute campaign cap; SPEC §4.3's 30-core-second table line should be split
   into the in-campaign keep/rank tables and the offline model tables.
2. **P7 fixture text.** SPEC §9.2 lists P7 `6,7,8,10` as `[0,0,0,2]` with the
   annotation "no run". The 6-7-8 suffix is a three-card run under the rules in
   §3.3, so the rules-correct array is `[0,0,3,2]`. The test asserts the
   rules-correct values and this conflict is recorded in the Phase A report.
3. **Explorer starter grid.** The static fallback and interactive page show the
   starter distribution as a compact 13×4 heat strip per row rather than a
   full-size mini-grid for every row; this keeps the single-file page well
   below 2 MB while preserving the starter information.
4. **Fig02 layout.** The per-component 95% intervals do not stack with a
   meaningful joint interval, so the figure uses grouped bars with component
   intervals instead of a stacked bar. The identity `A+B+C=T` is still printed
   and tested in `decomposition.csv`.
5. **Exhaustive pegging state mean.** `scripts/measure_pegging.py` reports an
   exhaustive maximum for the known worst matchup and a labelled sample mean;
   the exhaustive mean over every legal 4v4 rank matchup is deferred because its
   cost is not part of the Phase A gate.

6. **Full-campaign model-arm runtime — resolved 2026-11-30.** The Phase A
   oracle search priced every (candidate discard, sampled opponent pair) with a
   Python closed-form call. It is now one vectorised 4-rank lookup per
   candidate over the 91×91 rank-pair grid, and the exact-uniform discard
   weights are cached per 46-card pool, so the same estimand (same M, same
   seeds, same draws) costs far less. Measured serial arm cost is
   0.287 s/pair, i.e. ~690 core-s for 2,400 pairs, below the spec's 895 row
   (Phase A: ~6,000). Measured full run, 12 workers: tables 0.6 s, main 57.4 s,
   PIMC 273.5 s, model 154.3 s, seat 6.8 s, census 58.2 s,
   statistics/summaries/figures/report/report-write 3.4 s; total 556.7 s
   (<= 900 s). The host delivered roughly 4.5x, not 12x, so wall times are
   above the serial/12 extrapolation even though total CPU is ~2.4k core-s,
   well inside the spec's 7,435 core-s envelope. No M or n reduction was taken.
7. **PIMC game count — deviation kept.** Phase A reuses one clairvoyant `AX`
   game per pair for both PIMC replicates (three games per pair) instead of
   replaying `AX` inside every replicate (four). The gap still uses paired
   common random numbers, and the extra `AX` replay would add cost without
   changing the estimand (the `AX` cell is deterministic for a fixed deal).
   It remains the cheaper valid choice; `artifacts/manifest.json` now records
   `games_per_pair = 3` and the total game count.
8. **Census stratification.** The 1,000-hand census alternates dealer/non-dealer
   and samples hands uniformly; it does not yet stratify by rank composition.
   The argmax share remains descriptive, but the spec's stratification wording
   should be implemented or the deviation stated in the article.
9. **Auxiliary-arm intervals — fixed 2026-11-30.** The PIMC, model and seat
   arms applied `percentile_interval` to the raw per-pair values, which
   reported the between-pair spread rather than the uncertainty of the mean
   (the model bound printed ~9 points instead of ~0.29). They now use the same
   joint paired bootstrap as the main contrasts, so the H5/H6 rules see actual
   95% intervals for the mean. The verify gate's tolerance was raised from
   1e-6 to 2e-6 because the committed summaries carry six decimals and a
   contrast recomputed from two rounded cell means can differ by 1.5e-6.
10. **Three robustness checks not run — Phase C deviation.** R1 (odd/even seed
    split), R2′ (scripted versus adaptive greedy) and R3 (own-points versus
    net-differential pegging) have no committed summary and were not run in the
    final campaign. The README, ARTICLE §6 and `docs/results.md` report this as
    a deviation; no weaker substitute claim is made. Running them requires a
    new campaign arm, which Phase C forbids.
11. **Pegging-share provenance.** The 7.6% pegging share of campaign core time
    is the SPEC §4.3 planning figure (`3 × 8.93 × 0.91 ms` over the per-pair
    budget), not a per-run measurement from the stage timings. It is labelled
    as a share of core time and does not gate the result, but a future run
    should derive it from measured stage timings and cell counts.
