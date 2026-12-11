# TRACE-HR executive summary

## Finding

A two-year Cook County methods demonstration compared transparent parcel rankings under 5%, 15%, and 25% budgets. Prior neighborhood sale-gap signals enriched the high sale-discrepancy proxy subset versus random selection at 5% in both years: 40.6% versus 10.0% in 2019 and 35.4% versus 8.9% in 2020. Only 2.8% and 3.2% of selected parcels under that signal had an eligible matched sale. Rankings varied by year and strategy.

These results concern a filtered sale-price-discrepancy proxy. They do not show confirmed assessment errors, causal improvement from human desk review, reviewer productivity, or population-wide valuation accuracy.

## Evidence status

The analysis uses a current assessed-values API snapshot, an earlier sales export, and two official historical reconstructions. The current assessed-value counts differ from the missing Phase 1 source, so the saved Phase 1 stage estimates are not reproduced. The new reconstructed 2019/2020 contrasts are observational and differ in sample and endpoint from preserved baselines.

The exact 5%, 15%, and 25% benchmark set includes 96 rows across two years, two allocation scenarios, and eight strategies, with 500 reproducible random draws. Temporal and township-excluded model validation was run internally. ACS equity joins, geometry-based local spatial statistics, conformal intervals, ensemble disagreement, reviewer time, and substantiated-error labels remain unavailable or unexecuted.

## Release contents

The final paper is `manuscript/FINAL_MANUSCRIPT.md` with matching DOCX/PDF and blinded DOCX/PDF. Reproduction instructions, source provenance, aggregate results, 41 passing synthetic/unit checks, claims matrix, and publication audit are included in this package. No parcel-level queue or source data is redistributed.

## Repository state

The release is committed locally on branch `main` and tagged `trace-hr-peer-review-v1`. No dedicated journal repository remote is configured. The parent checkout's only remote belongs to the separate Project repository, so no push was made.
