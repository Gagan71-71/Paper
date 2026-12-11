# Final validation record

## Empirical execution

- Command: `MPLCONFIGDIR=/private/tmp/cook_county_mplconfig /opt/anaconda3/bin/python trace_hr/run_analysis.py --assessed <verified S1 path> --sales publication_readiness/recovered_sources/socrata_exports/wvhk-k5uv_parcel_sales_current.csv --project-root . --output-dir trace_hr/results --draws 500 --seed 3102026`
- Result: completed 2026-12-11 21:26 UTC; outputs include 96 allocation rows, 2 reconstructed stage comparisons, assessment-stage and sale-proxy tables, township/value-tier summaries, figures, and run metadata.
- Inputs: hard-coded SHA checks in the script and metadata; hashes and dimensions in `trace_hr/SOURCE_PROVENANCE.csv`.
- Independent model-run files rechecked this release: four Parquets, with exact schema dimensions, row counts, sizes, and expected SHA-256 hashes (Feb 11 and July 30 runs). They are diagnostic only, not model input to this paper.
- Warnings: pandas disabled `numexpr` because the installed version emitted an incorrect-results warning; analysis completed with pandas' non-numexpr path. Matplotlib/fontconfig reported unwritable default caches; writable temporary cache variables resolved rendering/execution.

## Tests

Commands:

```sh
MPLCONFIGDIR=/private/tmp/cook_county_mplconfig XDG_CACHE_HOME=/private/tmp /opt/anaconda3/bin/python -m unittest trace_hr.test_run_analysis -v
PYTHONPATH='publication_readiness/benchmark_validation:publication_readiness/geo_holdout:publication_readiness/source_audit:publication_readiness' MPLCONFIGDIR=/private/tmp/cook_county_mplconfig XDG_CACHE_HOME=/private/tmp /opt/anaconda3/bin/python -m unittest discover -s publication_readiness/benchmark_validation -v
PYTHONPATH='publication_readiness/geo_holdout' /opt/anaconda3/bin/python -m unittest discover -s publication_readiness/geo_holdout -v
PYTHONPATH='publication_readiness/source_audit' /opt/anaconda3/bin/python -m unittest discover -s publication_readiness/source_audit -v
PYTHONPATH='publication_readiness' /opt/anaconda3/bin/python -m unittest discover -s publication_readiness -p 'test_run_historical_stage.py' -v
```

**Final outcome: 41 passed, 0 failed** across TRACE-HR allocation invariants (7), empirical/allocation helper tests (19), geographic holdout core (7), source recovery audit (3), and historical-stage source selection (5). These are unit/synthetic checks, not independent empirical validation. An earlier combined module invocation produced five import errors because sibling module paths were omitted; the test collections were rerun successfully with explicit search paths.

## Manuscript rendering and claim checks

- Created final and blinded Markdown/DOCX/PDF from the same manuscript content.
- Rendered both DOCX files to PDF/PNG via the bundled document renderer. Each produced eight pages. All eight pages were inspected in page-contact-sheet view; no clipping, overlap, or missing figures observed.
- Blinded DOCX/PDF omit author names and acknowledgments. No author fields were supplied.
- All six references cited in the manuscript are marked metadata/source verified in `CITATION_VERIFICATION.csv`; claims are limited to the verified scope.
- Result values in the abstract/results were cross-checked to `sale_proxy_accuracy_by_stage.csv`, `reconstructed_stage_comparisons.csv`, and `allocation_benchmarks.csv`. Machine-readable status is in `CLAIM_EVIDENCE_MATRIX.csv`.
- A clean isolated-environment full empirical rerun was not performed during final packaging. The reproduced outputs are from the recorded 2026-12-11 run.

## Preservation and repository controls

No original source bytes or preserved Phase 1 output files were changed. The enclosing Git checkout has unrelated dirty files and its only remote is the broader `Project.git`; no dedicated Cook County journal remote or branch was verified. No parent-repository commit, push, or tag was created. This prevents publishing to the wrong project while preserving unrelated work.
