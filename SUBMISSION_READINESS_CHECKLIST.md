# Submission-readiness checklist — TRACE-HR

**Status updated:** 17 December 2026  
**Current review branch:** `fix/trace-hr-attribution-reproduction-2026-12-17`

## Established for the v1.0.0 empirical demonstration

- [x] The study is framed as a prioritization-method demonstration using sale-price-discrepancy proxies, not as a causal evaluation of human review.
- [x] The missing Phase 1 source snapshots are identified; the current snapshots and historical reconstructions are not described as exact substitutes.
- [x] The 2019–2020 allocation analysis and its recorded 5%, 15%, and 25% budget comparisons are retained.
- [x] The source provenance register, data dictionary, aggregate results, and historical run metadata are present.
- [x] The historical validation record reports 41 synthetic/unit checks passing. That is a recorded 11 December result, not a fresh run in this review session.
- [x] The 17 December review corrected the v1 Markdown's 2020 countywide random-baseline figure to $80,647 and the 2020 matched count to 43,245.
- [x] The value-tier code and aggregate CSV labels now describe the tiers as current-year mailed value, matching the value actually used by the code.
- [x] The README command now uses valid single-backslash shell continuations.
- [x] The authorship record distinguishes the author's research and validation design from Claude's coding assistance and records the known manuscript-writing history.

## Not ready for external submission

- [ ] Regenerate the final and blinded DOCX/PDF files from the corrected manuscript source. The current binary copies predate the 17 December corrections and must not be submitted.
- [ ] Inspect the regenerated files' visible content, figures, references, and embedded metadata.
- [ ] Obtain the v4 LaTeX manuscript and source figures, then apply and verify the corrections in the 17 December audit. The v4 source and its underlying result files were not present in the repository material reviewed here.
- [ ] Recover the original `rebuild_v2/` and `rebuild_v3/` source folders and outputs. A newly written implementation is not a substitute for the original analysis.
- [ ] Run the seven-year analysis against the real county and Census inputs; compare every reported result and explain every difference.
- [ ] Verify the ridge association value against the original `incremental_association.csv`.
- [ ] Independently review the cited papers in full text and update the citation-verification record.
- [ ] Ask the ICAD organizers whether the documented AI-assisted writing history is eligible under their human-authorship requirement.
- [ ] Confirm the author's intended license and the third-party data-use terms before adding an open-source license.
- [ ] Remove or archive duplicate/outdated manuscript copies in the original evaluator export after the correct source package is available.

## Reproduction package status

The uploaded seven-year reproduction package was inspected separately. Its Python files compile, its two acquisition tests pass, and its synthetic demo completes for 2019–2020. The full test suite cannot be run from the isolated ZIP alone because it imports the repository's `trace_hr` package. No real county/Census run was performed. The package is not yet committed to this branch and must not be represented as a completed independent reproduction.

## Release decision

**Not submission-ready.** The v1 Markdown corrections are committed on this review branch, but the binary manuscript files remain stale and the v4 manuscript, original v2/v3 code, figures, and real-data reproduction are still outstanding. Do not merge this branch into `main` or submit the existing DOCX/PDF files as final.
