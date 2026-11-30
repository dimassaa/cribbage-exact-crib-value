# References

Every entry below was fetched and read on **2026-11-29**. The verification
status is `[verified]` for all eight; no citation is included from memory alone,
and no entry has a `[to verify]` state. Where a DOI exists it is given;
otherwise the stable URL used for the fetch is given. "Used for" names the
section or test that actually relies on the source.

| # | Reference | DOI / stable URL | Fetched | Status | Used for |
|---|---|---|---|---|---|
| 1 | McLeod, J. *Six Card Cribbage.* Pagat.com. | https://www.pagat.com/adders/crib6.html | 2026-11-29 | [verified] | rules; pegging fixture P6; the counting example |
| 2 | American Cribbage Congress. *Cribbage Official Tournament Rules*, 2025 edition. | https://www.cribbage.org/NewSite/rules/rulebook_2025.pdf | 2026-11-29 | [verified] | rule 1.5.f (show order), 1.6 (discard), 1.7 (nobs in the crib; four-card crib flush scores zero), 7.1 (no play above 31) |
| 3 | Martin, P. L. (2000). *Optimal Expected Values for Cribbage Hands.* HMC Senior Theses 122, Claremont. | https://scholarship.claremont.edu/hmc_theses/122/ (PDF: https://web.archive.org/web/20240513214548/https://scholarship.claremont.edu/cgi/viewcontent.cgi?article=1125&context=hmc_theses) | 2026-11-29 | [verified] | 8.2939 and the hand/crib bounds; Appendix C admits the 48-starter crib approximation; validation in `scripts/verify_prior_result.py` |
| 4 | Kendall, G., Shaw, S. (2003). Investigation of an Adaptive Cribbage Player. *Computers and Games (CG 2002)*, LNCS 2883, 29–41. | https://doi.org/10.1007/978-3-540-40031-8_3 | 2026-11-29 | [verified] | evolved discard strategy as the only learned component |
| 5 | Kelly, R. (2017). *Comparison of Monte Carlo Tree Search Methods in the Imperfect Information Card Game Cribbage.* BSc (Hons), Memorial University of Newfoundland. | https://davechurchill.ca/publications/pdf/theses/RichardKelly_Thesis_Honours.pdf | 2026-11-29 | [verified] | full two-player implementations; 60% first-dealer win rate with random play over one million games |
| 6 | Schell, M. (2002). *Schell's discard tables.* Cribbage Forum. | http://www.cribbageforum.com/SchellDiscard.htm; provenance at http://www.cribbageforum.com/YourCrib.htm | 2026-11-29 | [verified] | the two 13×13 matrices, star classes and the 86,755-discard corpus |
| 7 | Weisstein, E. W. *Cribbage.* MathWorld. | https://mathworld.wolfram.com/Cribbage.html | 2026-11-29 | [verified] | the 12,994,800-hand distribution, the expectation 60759/12740, and scoring rules |
| 8 | Puterman, M. L. (1994). *Markov Decision Processes.* Wiley. | https://doi.org/10.1002/9780470316887 | 2026-11-29 | [verified] | expected-total-reward optimality framing for the best-response solver |

## Verification notes

- Martin's value is reproduced by our own code, not taken on trust:
  `7,767,205,480 / 936,491,920 = 8.293937528046…` over all 20,358,520 hands.
  The 6-decimal rounding is 8.293938.
- The ACC chart and Pagat agree on nobs in the crib, the four-card crib flush
  scoring zero, and the 31 cap. No source disagreement is claimed.
- Schell's matrices are transcribed into `src/cribbage/data/schell_tables.json`
  (91 values per matrix) and checked symmetric by
  `tests/test_crib_ev.py::test_schell_tables_symmetric_and_91_values`.
- No citation in `README.md`, `ARTICLE.md`, `docs/method.md` or
  `docs/results.md` is outside this list. If a source could not be fetched and
  confirmed on 2026-11-29 it was removed rather than cited from memory.
