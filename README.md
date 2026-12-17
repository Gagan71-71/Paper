# TRACE-HR Cook County research package

This repository evaluates transparent parcel-prioritization strategies under fixed review-capacity budgets. The empirical endpoint is a **sale-price-discrepancy proxy**. The study does not establish confirmed assessment errors or a causal benefit from desk review.

## Research question

Can lagged assessment and neighborhood signals prioritize parcels with large subsequent sale-price discrepancies more effectively than random selection, under 5%, 15%, and 25% allocation budgets?

The demonstrated strategies rank the full eligible residential population for 2019 and 2020. Random allocation uses 500 draws without replacement; targeted strategies include prior value change, prior parcel gap, prior neighborhood gap, low comparable support, prior stage disagreement, an equal-percentile combined score, and a Ridge proxy model with prior-year training and township holdout. Sale outcomes are evaluated only where filtered matched transactions exist. The sales are selective and do not constitute independent adjudicated error labels.

## Repository contents

- `manuscript/`: manuscript source and generated submission files. **The DOCX/PDF copies have not yet been regenerated after the 17 December Markdown corrections and must not be submitted as current versions.**
- `trace_hr/run_analysis.py`: reproducible end-to-end analysis.
- `trace_hr/test_run_analysis.py`: allocation invariants and deterministic behavior tests.
- `trace_hr/results/`: aggregate tables, charts, metadata, and output hashes.
- `trace_hr/SOURCE_PROVENANCE.csv`: public-safe source version, hash, and classification register.
- `trace_hr/DATA_DICTIONARY.csv`: analytic field descriptions.
- `CITATION_VERIFICATION.csv`: audited bibliography records and verification scope.
- `publication_readiness/`: source gate, audit, evidence matrix, validation report, and reproduction guide.
- `AUTHORSHIP_AND_AI_USE.md`: author-contribution statement and repository attribution-audit record.

No parcel-level queue or restricted raw data is included. Source files are stored separately. Do not place them in the release package.

## Reproduction

Use Python 3.11+ with the dependencies in `requirements.txt`. Provide four read-only inputs at local paths: the 2016–2020 scoped assessed-values API CSV, the verified earlier parcel-sales CSV, the official 2019 cohort reconstruction, and the official 2020 COVID-adjustment reconstruction. Verify SHA-256 values in `trace_hr/SOURCE_PROVENANCE.csv` before execution. The acquisition manifest and the source-gate report explain that two files are current or earlier snapshots and two are historical reconstructions, not exact Phase 1 originals.

```sh
MPLCONFIGDIR=/tmp/cook_county_mplconfig python -m pip install -r requirements.txt
python -m unittest trace_hr.test_run_analysis -v
python trace_hr/run_analysis.py \
  --assessed /path/to/Assessor_Assessed_Values_uzyt-m557_2016-2020_residential_20261211.csv \
  --sales /path/to/wvhk-k5uv_parcel_sales_current.csv \
  --project-root . \
  --output-dir trace_hr/results \
  --draws 500 --seed 3102026
```

The historical reconstructions are resolved under `publication_readiness/recovered_sources/socrata_exports/` by the script. To run from another checkout, place those two files at those paths or adapt the documented input paths without changing source bytes. Check the resulting `run_metadata.json`, tables, and SHA manifest against the release records.

The proposed seven-year (2019–2025) reproduction package supplied for review is not yet part of this branch. Its synthetic demo and acquisition tests run, but the complete suite requires the repository's v1 source and it has not been run against the real county and Census inputs. Do not describe it as an independent reproduction.

## Authorship and use

The author originated the research questions and owned the validation design, checks, comparison criteria, and interpretation. Claude was used for code implementation and automated checks. The project history also records Claude drafting text in v2/v3 and technical support documents; the v4 rewriting history and v1 prose origin are not fully established. See [`AUTHORSHIP_AND_AI_USE.md`](AUTHORSHIP_AND_AI_USE.md) before using any manuscript version for submission.

## Evidence boundaries

The exact Phase 1 source gate remains incomplete. The new API snapshot's annual counts differ materially from the missing Phase 1 extract. The earlier verified sales export is not the requested 2026-12-10 snapshot. Historical cohorts are official reconstructions, not byte-equivalent originals. Accordingly, old Phase 1 aggregate results are not described as reproduced. New stage comparisons are observational; allocation metrics are conditional proxy results; model holdout is internal to the two-year Cook County demonstration. No reviewer-time, substantiation, conformal calibration, independent ensemble, ACS equity join, or geometry-based local spatial autocorrelation results are supplied.

## Data, ethics, and licensing

Source data remain external and are not redistributed. The package reports aggregate results and excludes parcel identifiers. The manuscript includes an ethics and privacy statement. No license is asserted pending review of authorship and third-party data-use terms; obtain that review before external distribution.

## Source release provenance

This staging copy was prepared from source commit `28c0567622e5ba4875163fb1128407fb606d4c97`, tag `trace-hr-peer-review-v1`, release archive `release/TRACE_HR_peer_review_release_1.0.0.zip`. It contains only the approved release archive contents; raw Cook County parcel data and credentials are excluded.
