# Reproduction guide

## Environment

The reference run used Python 3.14.6, pandas 3.1.2, NumPy 2.4.6, scikit-learn 1.9.0, PyArrow, and Matplotlib. Install from `requirements.txt`; pin transitive dependencies for archival execution if reproducing outside the reference environment.

## Inputs and gates

The core run requires the files in `trace_hr/SOURCE_PROVENANCE.csv` for S1–S4. Verify each SHA-256 before use. S1 is a current scoped API snapshot; S2 is an earlier sales export; S3 and S4 are official historical reconstructions. These do not pass the exact Phase 1 source gate. The two current API acquisitions S5 and other supplemental sources are not required for this analysis. Never substitute them for S1–S4 without a new versioned run.

## Commands

```sh
python -m pip install -r requirements.txt
python -m unittest trace_hr.test_run_analysis -v
MPLCONFIGDIR=/tmp/cook_county_mplconfig python trace_hr/run_analysis.py \
  --assessed /external/Assessor_Assessed_Values_uzyt-m557_2016-2020_residential_20261211.csv \
  --sales publication_readiness/recovered_sources/socrata_exports/wvhk-k5uv_parcel_sales_current.csv \
  --project-root . --output-dir trace_hr/results --draws 500 --seed 3102026
```

Place the two historical reconstruction files at their recorded locations under `publication_readiness/recovered_sources/socrata_exports/` before running. The analysis verifies hard-coded expected checksums for its four inputs and writes aggregate-only results. Do not include PINs in released outputs.

## Outputs and checks

The run produces assessment-stage movement, stage-specific and tier/township sale-proxy metrics, reconstructed stage comparisons, 96 benchmark rows, township and value-tier allocations, two figures, and `run_metadata.json`. Check that the 96 benchmark rows cover years 2019/2020, budgets 5/15/25, two allocation scenarios, and eight strategy entries (including repeated random baseline). Confirm selected counts equal exact requested quotas and source metadata matches the manifest. The recorded random draws are allocation simulations, not confidence intervals for the population.

The checked-in results were produced on 2026-12-11 with seed 3102026 and 500 random draws. A clean-environment full rerun was not independently performed during the release phase. Synthetic tests do not count as empirical validation. Original Phase 1 result hashes are maintained in the sibling data project and are outside this repository.
