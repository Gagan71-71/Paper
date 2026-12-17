# Final release audit — TRACE-HR

**Audit date:** 2026-12-11. **Study classification:** empirical methods demonstration using sale-price-discrepancy proxy outcomes, with descriptive reconstructed stage comparisons. It is not a causal human-review study.

## Data and provenance

The analysis inputs were hash-checked by `run_analysis.py`: scoped current API assessed values (5,448,519 rows; SHA-256 `3e284c…f4fa48`), earlier verified sales export (2,716,366 rows; `dd7bb2…fe313`), 2019 official cohort reconstruction (293,584 rows; `76cb82…441ee`), and 2020 official COVID-adjustment reconstruction (1,107,554 rows; `60fa4b…39f7e`). Full hashes are in `trace_hr/SOURCE_PROVENANCE.csv`. Phase 1 source gate remains incomplete: the assessed snapshot and dated sales export are not original equivalents. The current assessed export row counts materially differ from Phase 1. The 2020 reconstruction includes 223 selected rows with missing reference/adjusted values. Four township codes and four Board values are missing in assessed records. No source was silently substituted.

Sales processing retained eligible residential warranty/trustee, single-parcel, nonrepeat, at-least-$10,000, not-deed-filtered, non-land sales and selected the latest eligible sale by PIN/year. There were zero source-year/date-year mismatches. Same-year proxy matches were 39,510 (2019) and 43,245 (2020); the 43,246 figure is the filtered 2020 sales count before the final match. selected strategy sale-match coverage is much lower, Selected-strategy sale-match coverage is much lower, generally around 2–5%.

Other sources: historical universe snapshot was checked as a version-labeled join diagnostic, not a core outcome input; four Feb/July 2026 model-run Parquets were SHA-256 revalidated as diagnostic originals, not used for this analysis. The two incomplete permit fragments (62,288,392 and 29,106,176 bytes) were parsed only for aggregate quality diagnostics: among parser-retained rows, permit_year disagreed with date_issued year in 68/207,961 and 14/99,220 rows; 75 and 16 values respectively were outside 1900–2100. Malformed rows were skipped, so these are partial-fragment diagnostics only; the permit files were excluded. Appeals/census/spatial sources were not used for reported findings.

## Executed research

- Assessment stage movements and sale-proxy metrics by year, stage, township, and value tier are in `trace_hr/results/`.
- Reconstructed stage comparisons and join quality are in `reconstructed_stage_comparisons.csv` and `historical_reconstruction_join_quality.csv`.
- 96 equal-budget benchmark rows cover 2019/2020 × 5/15/25% × countywide/township-proportional × 8 strategy rows. Exact selected counts are met. Random baseline uses 500 seeded full-population draws. Deterministic strategy uncertainty uses township-cluster bootstrap; random draw intervals are simulation quantiles.
- The expected sale-gap model is trained on prior-year outcomes and excludes the held township. Geographic validation is internal to available Cook County records, not external validation.
- Figures are generated from the aggregate output tables. The expected-gap endpoint is never described as human-review benefit.

## Findings and claim status

- **Proxy-supported:** lagged neighborhood-gap selection enriched the high-discrepancy sale proxy subset at the countywide 5% budget in both demonstrated years. Precision was 40.6% (2019) and 35.4% (2020), against random averages of 10.0% and 8.9%; matched coverage among selected parcels was 2.8% and 3.2%. Strategy performance varied across years.
- **Descriptive only:** 2019 pipeline-to-first-pass reconstructed comparison (n=11,425) showed $2,961 mean discrepancy reduction; 2020 pipeline-to-formula-adjusted comparison (n=11,129) showed $9,900 mean worsening. Neither identifies desk-review effect.
- **Blocked/unverified:** exact reproduction of Phase 1 results; causal human-review benefit; error substantiation and reviewer effort; conformal intervals, ensemble disagreement, ACS equity joins, geometry-based spatial statistics, 2021–2026 stage analysis.

See `CLAIM_EVIDENCE_MATRIX.csv` for claim-by-claim status.

## Validation and release boundary

The TRACE-HR unit tests passed 7/7. Additional historical/helper test discovery is recorded in `FINAL_VALIDATION.md`. A clean environment end-to-end rerun, DOCX/PDF rendering inspection, and manuscript-to-output automated cross-check are required before external submission. The enclosing Git repo remote points to the unrelated Project repository; no verified dedicated Cook County journal remote was found. No commit or push was made to the enclosing repository to preserve unrelated work and avoid misdirected publication. A local release bundle is prepared but remains unpublished.


## Follow-up corrections — 17 December 2026

The following corrections were made on a separate review branch:

- The v1 Markdown manuscript now reports 43,245 matched 2020 sales; 43,246 is retained only where it describes the filtered count before the final match.
- The 2020 countywide random-baseline mean absolute gap is corrected from $80,387 to $80,647 in the v1 Markdown abstract and results. The 2020 matched count is 43,245; 43,246 is the filtered count before the final match.
- The README shell command now uses single backslash line continuations.
- The current authorship record distinguishes the author's research validation design and criteria from Claude's coding implementation and records the separate evidence of AI-assisted drafting in v2/v3 and support documents. The v1 value-tier labels in the analysis code and aggregate CSV now say current-year mailed value, not prior value.

These edits do not close the remaining release items. The DOCX and PDF versions have not yet been regenerated from the corrected Markdown or checked for embedded metadata. The v4 LaTeX manuscript and its source outputs were not present in the repository material available for this update, so its numerical, methodological, and 250-word abstract corrections remain open. The original v2/v3 rebuild folders, four final figures, real-data reproduction, citation-by-citation reading, and license decision also remain outstanding. The proposed seven-year reproduction code has not been committed or run successfully against the real inputs. Do not describe this branch as a completed reproduction or submission-ready release.
