# Deferred improvements

Tracked items that are intentionally outside the current stage. None is silently
dropped.

1. **Model-table Monte Carlo draws.** Phase A generated `model_tables.json` with
   M = 2,000 for μ1 and M = 200 for μ2 so the repository can be built and smoked
   inside the Phase A budget. The spec's offline target is M = 20,000 per entry.
   The controller should regenerate the tables with `make model-tables` before
   the final campaign and record the new digests in the manifest.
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

6. **Full-campaign model-arm runtime.** With M = 200 the model arm costs about
   2.5 s per pair for four games in the Phase A implementation, so the
   2,400-pair arm is roughly 6,000 core-seconds before the PIMC and main arms.
   The spec budget for that row is 895 core-seconds. The controller should
   either regenerate a faster oracle candidate search or accept a documented
   M reduction; do not silently change M, because the manifest must record it.
7. **PIMC game count.** Phase A reuses one clairvoyant `AX` game per pair for
   both PIMC replicates (three games per pair) instead of replaying `AX` inside
   every replicate (four). The gap still uses paired common random numbers, but
   the row count differs from the spec's 4,000-game wording; record the actual
   count in the campaign manifest.
8. **Census stratification.** The 1,000-hand census alternates dealer/non-dealer
   and samples hands uniformly; it does not yet stratify by rank composition.
   The argmax share remains descriptive, but the spec's stratification wording
   should be implemented or the deviation stated in the article.
