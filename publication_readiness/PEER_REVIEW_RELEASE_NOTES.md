# Peer-review release notes

This release presents TRACE-HR as an empirical methods demonstration with proxy outcomes, not a causal evaluation of Cook County desk review. It includes the full executed 2019–2020 allocation benchmark set (5%, 15%, and 25%; countywide and township-proportional), a reproducible random baseline, lagged signals, and temporal plus township-excluded model scoring.

The report distinguishes the current assessed-values API snapshot, an earlier sales export, and two official historical cohort reconstructions. None is mislabeled as the missing Phase 1 original. The historical reconstructed stage comparisons differ from the saved Phase 1 estimates in endpoint and sample size; no exact reproduction claim is made.

## Established in this release

- Input hashes and row counts recorded in source provenance and run metadata.
- Exact budget selection and township quota invariants covered by synthetic tests.
- 96 allocation benchmark rows generated with 500 seeded random draws.
- Aggregate output tables and figures included; parcel-level identifiers and queues excluded.
- The internal expected-gap model uses prior-year labels and excludes each held township from model fitting.

## Not established

- Causal improvement from human review, substantiated errors, reviewer time, or cost effectiveness.
- Exact Phase 1 reproduction; seven original source dependencies remain incomplete.
- Population-wide accuracy or equity, because eligible sales are selective and matched coverage is low.
- Conformal coverage, independent ensemble disagreement, geometry-based local spatial autocorrelation, or ACS tract equity.
- Out-of-jurisdiction or future-year generalization.

No external publication or repository push is performed by this release package. The enclosing Git checkout has an unrelated remote and unrelated dirty files; release commit/push is withheld to avoid writing to the wrong Cook County repository.
