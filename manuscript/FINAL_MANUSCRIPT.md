# TRACE-HR: A Capacity-Constrained, Spatially Aware Framework for Prioritizing Human Review in Automated Residential Property Assessment

## Abstract

**Background.** Assessment agencies have limited capacity to inspect and review parcel records. A ranking system could help direct attention, but transaction labels are selective and a large sale-price discrepancy is not itself proof of an incorrect assessment or a correctable error.

**Objective.** We evaluate whether transparent, lagged signals can prioritize residential parcels with large subsequent sale-price discrepancies under fixed review budgets, and assess the data and design requirements for evaluating actual human review.

**Data.** The empirical demonstration combines a current Cook County Assessor assessed-values API snapshot covering tax years 2016–2020, a separately verified parcel-sales snapshot, and official historical reconstructions for 2019 and 2020. These files are not the missing Phase 1 snapshots. The eligible ranking populations contain 1,090,000 parcels for 2019 and 1,090,169 for 2020. The filtered, latest-sale label subset contains 39,510 and 43,246 parcel-year records, respectively.

**Methods.** We rank the full eligible population using five prior-period signals, an equal-percentile combined score, a Ridge sale-gap model trained on the prior year, and random selection. We compare countywide selection with exact township-proportional quotas at 5%, 15%, and 25% budgets. The model evaluation uses temporal training and leave-one-township-out scoring. We report sale-match coverage and sale-price discrepancy outcomes only for parcels with eligible sales. The experiment uses 500 reproducible random draws and township-cluster bootstrap intervals for targeted strategies.

**Results.** At the 2019 countywide 5% budget, the lagged neighborhood-gap score selected a sale-matched subset with a 40.6% high-discrepancy proxy precision and $62,208 mean absolute sale-price gap, versus random-draw averages of 10.0% precision and $73,635. At the same budget in 2020, the prior-neighborhood-gap score had 35.4% precision and $71,513 mean absolute gap; the random averages were 8.9% and $80,387. Sale-match coverage among selected parcels was only 2.8% and 3.2% for these strategies, so these estimates apply to a small, selected subset. Rankings varied by year, budget, strategy, and geographic allocation. They do not measure correction, substantiation, reviewer productivity, or causal benefit.

**Conclusions.** Lagged neighborhood sale-gap signals can enrich a sale-discrepancy proxy set in this demonstration, but a deployable review policy is not established. Results are proxy-supported and version-specific. Evaluating human review requires verified historical inputs, review assignment and effort records, and independently adjudicated outcomes.

**Keywords:** property assessment; automated valuation; human review; allocation; spatial validation; sale-price ratio; public administration

## 1. Introduction

Mass appraisal systems must value many properties with limited assessment and review capacity. Automated valuation models (AVMs) can make large-scale predictions, while human review can inspect unusual records, property characteristics, or appeals. The operational question is not simply whether a model predicts accurately. It is how to allocate scarce attention, how to measure whether review changes a decision, and how to avoid treating uncertain or selectively observed outcomes as ground truth.

Property assessment research documents valuation performance and vertical and horizontal differences in assessment outcomes (Steurer et al., 2021; McMillen & Singh, 2020; Avenancio-León & Howard, 2022). Human–AI research also shows that algorithmic advice can shape public-sector decisions, with effects that depend on institutional context and workflow (Alon-Barkat & Busuioc, 2023). Professional mass-appraisal guidance also emphasizes validation across property segments and ratio-study diagnostics (IAAO, 2025). These literatures motivate careful evaluation, but they do not establish that a particular parcel ranking improves Cook County assessments. In particular, a parcel's absolute difference between an assessed value and a transaction price is a noisy proxy. It may reflect sale selection, timing, transaction terms, property changes, market movement, or assessment error.

This paper presents TRACE-HR, a transparent framework for ranking parcels for possible human attention under capacity constraints. We ask: (1) Can lagged, interpretable signals prioritize parcels with large subsequent sale-price discrepancies better than random allocation? (2) How stable are these rankings across years, budgets, and township allocation rules? (3) What evidence is needed to estimate the incremental effect of desk review rather than the accuracy of mailed values or a post-review stage?

The contribution is an empirical demonstration and evaluation protocol, not a causal evaluation of human review. We distinguish the observed sale-price discrepancy proxy from substantiated assessment error and from a correction caused by a reviewer. This distinction is essential because reviewer assignments, review minutes, substantiation decisions, and a complete historical pre-review/post-review panel are unavailable in the validated sources used here.

## 2. Study setting and source provenance

Cook County assessment records describe parcels and published assessment stages. We use four data inputs, with source classifications kept explicit in the machine-readable provenance register.

1. **Assessed values:** Cook County Socrata resource `uzyt-m557`, extracted as a scoped current API snapshot for 2016–2020 residential records on 2026-12-11. It contains 5,448,519 rows and 19 fields. Tax-year row counts are 1,089,205 (2016), 1,089,448 (2017), 1,089,697 (2018), 1,090,000 (2019), and 1,090,169 (2020). These counts materially differ from the missing Phase 1 assessed-values snapshot. Values were scaled by ten to dollars as recorded by the analysis implementation, consistent with the source convention documented in the extraction records. This is a current API snapshot, not the historical original.
2. **Parcel sales:** the verified `wvhk-k5uv` sales snapshot has 2,716,366 rows and 20 fields. It is an earlier distinct export, not the requested 2026-12-10 snapshot. The extraction pipeline parses transaction dates and keeps sales dated 2017–2020, residential classes, warranty or trustee deed types, single-parcel transactions, nonrepeat sales under the source flag, transactions of at least $10,000, sales not deed-filtered, and transactions not identified as land-only. The latest eligible sale by parcel and sale year is retained. This yields 38,622, 40,043, 39,510, and 43,246 records for 2017–2020. There were no source-year/date-year mismatches among date-window rows.
3. **2019 cohort:** an official historical cohort reconstruction has 293,584 records. It is not byte-equivalent to the missing full archive. Of these, 293,182 match on normalized PIN, class, and township to assessed values. The final sale-matched comparison includes 11,425 records.
4. **2020 cohort:** an official COVID adjustment replication reconstruction has 1,107,554 records; 296,945 selected South 2020 Modeling Pipeline residential records form the analysis cohort. There are 223 selected rows with missing reference and adjusted values. After PIN, class, township, and eligible-sale joins, 11,129 records enter the paired formula-stage proxy comparison.

The assessed-value extract has no duplicate PIN-year rows and includes 38 nonmissing township codes. Four township codes/names and four Board totals are missing. PINs are retained as strings; analytical joins normalize to 14-character identifiers, with a documented 2020 reconstruction PIN normalization where needed. Sales and assessment joins require compatible parcel, class, and township keys. The historical-universe extract contains tract identifiers and was checked in prior source validation, but census outcomes are outside this paper because no validated ACS join was executed. Permits are incomplete fragments with anomalous year values and are excluded. February 11 and July 30, 2026 model-run Parquets are source-verified diagnostics only and do not define the historical ranking population in this analysis.

The complete source inventory, checksums, schema details, and exclusions are supplied in `trace_hr/SOURCE_PROVENANCE.csv`, `trace_hr/DATA_DICTIONARY.csv`, and the acquisition and validation records. Original source files remain outside the manuscript repository. The seven exact Phase 1 dependencies remain incomplete; therefore the old Phase 1 aggregates are not claimed as reproduced.

## 3. Outcomes and estimands

For parcel (i) with eligible sale price (S_i) in year (t), and assessment value (A_{it}), the primary outcome is the absolute sale-price discrepancy, (|A_{it}-S_i|). A binary high-discrepancy indicator is defined relative to the 90th percentile of the prior-year sale-discrepancy distribution, so the cutoff is available at the decision time. These outcomes are available only for selected parcels with eligible matched sales. The estimand is therefore proxy enrichment among observed, filtered sales—not assessment error prevalence across all parcels.

For allocation strategy (r), year (t), and budget (b), we report the number of selected parcels, the fraction of selected parcels with a matched sale, mean absolute discrepancy among matched parcels, high-proxy precision and recall, false-positive rate relative to the proxy label, and sale-match coverage. Proxy precision, recall, and false-positive rate are not precision, recall, or false-positive rates for confirmed errors. The “observed sale gap per 100 assigned slots” is the sum of absolute discrepancies in the observed matched subset divided by assigned slots and scaled by 100; it is descriptive and depends on sale coverage.

## 4. TRACE-HR signals and experimental design

The eligible population is all residential assessment records in each target year. Strategies rank all eligible records, including parcels with missing risk features; missing scores are placed after observed scores and deterministic tie-breaking fills the exact budget. Budget size is the ceiling of the population multiplied by 5%, 15%, or 25%. Township-proportional allocation uses Hamilton apportionment to create integer quotas that sum exactly to the requested budget. Countywide selection ranks across the full county.

Signals are constructed using only prior-year or earlier information:

- **Prior value change:** magnitude of the preceding assessment value change.
- **Prior parcel sale gap:** magnitude of the preceding year's sale-price discrepancy where an eligible prior-year sale exists.
- **Prior neighborhood sale gap:** lagged neighborhood-level sale discrepancy summary.
- **Low comparable-sale support:** inverse measure of prior comparable-sale density.
- **Prior stage disagreement:** discrepancy between prior published stages.
- **Combined lagged risk:** equal-percentile aggregation of available component ranks; no learned weights are asserted.
- **Expected sale-gap model:** Ridge regression with median imputation and standardization, trained on prior-year sale labels. For each held township, training excludes that township. The 2019 model uses 2018 outcomes; the 2020 model uses 2019 outcomes. It estimates a sale-price-gap proxy, not expected human-review benefit.
- **Random allocation:** 500 without-replacement draws using seed 3,102,026. Each draw selects exactly the same number of parcels from the full eligible population.

We evaluate each deterministic strategy with township-cluster bootstrap intervals (1,000 resamples in the code). Random-draw quantiles summarize repeated allocation variability, not population sampling uncertainty. The model's township-excluded fit and prior-year training provide temporal and geographic separation for the proxy model, consistent with validation guidance for structured data (Roberts et al., 2017). This is not a claim of generalization to unseen counties, future years beyond the two-year demonstration, or real review outcomes.

## 5. Results

![Sale-proxy MAE by assessment stage and year](../trace_hr/results/stage_proxy_mae.png)

*Figure 1. Mean absolute discrepancy among parcels with eligible filtered sales. Results condition on observed sales and current API assessment records.*

### 5.1 Assessment stages and sales coverage

In the current API snapshot, 2019 same-year filtered sales support 39,510 matched parcel records and 2020 supports 43,246. The 2020 mailed-stage sale-proxy MAE is $80,667, median absolute error is $51,950, and MAPE is 26.97%. The 2019 mailed-stage values are $73,654, $46,570, and 29.15%, respectively. These figures describe the filtered sale subset in a current snapshot; they are not a reconstruction of the full county valuation accuracy.

Ratio-study diagnostics for mailed values also differ by year. In 2019, the median assessment-to-sale ratio is 0.921, COD is 30.41%, PRD is 1.115, and PRB is −0.134. For 2020, these are 0.881, 27.55%, 1.084, and −0.098. Their meaning is conditional on the sales filters, ratio definitions in the script, and observed sales. They should not be interpreted as population-wide equity findings.

Published stage movement is descriptive. A change from mailed to certified or Board value does not identify whether a desk review occurred, why a value changed, or whether accuracy improved. These stage movement tables are provided in `assessment_stage_movement.csv`; they are not causal effects.

### 5.2 Historical reconstructed comparisons

For the 2019 reconstructed pipeline-to-first-pass comparison, the 11,425 sale-matched records have MAE of $72,778 before and $69,817 after the stage change, a mean reduction of $2,961 (4.07%). The row-bootstrap 95% interval is $2,141 to $3,881; the township-cluster interval is $1,448 to $5,108 across 13 townships. Error decreased for 49.96% of records and increased for 49.49%; 0.55% were effectively unchanged. This is an observational stage contrast from reconstructed cohort data and a current API snapshot. It is not a desk-review treatment effect and does not reproduce the preserved Phase 1 estimate (n=5,263).

For the 2020 reconstructed modeling-pipeline-to-COVID-formula-adjusted comparison, the 11,129 matched records have MAE increase from $50,058 to $59,958, a mean error reduction of −$9,900 (−19.78%). Row-bootstrap 95% interval: −$10,281 to −$9,492; township-cluster interval: −$11,677 to −$8,203 across 11 townships. The absolute discrepancy worsened for 76.54% and improved for 23.46%. This is a formula-based adjustment comparison, not a desk-review treatment. The preserved Phase 1 comparison used a different outcome pairing and sample size (n=6,943); it is not reproduced here.

### 5.3 Equal-budget prioritization

![High-discrepancy proxy precision by allocation strategy](../trace_hr/results/allocation_proxy_precision.png)

*Figure 2. High-proxy precision under allocation strategies. Coverage varies by strategy; see benchmark tables.*


At 5% countywide budget, the random baseline averaged proxy MAE of $73,635 and high-proxy precision of 10.04% in 2019, with a 95% repeated-draw interval of $69,123–$80,532 for MAE and 8.71%–11.43% for precision. The prior-neighborhood-gap score yielded MAE of $62,208 (township-cluster interval $46,047–$86,355) and precision of 40.63% (cluster interval 28.78%–43.88%). It selected 1,536 sale-matched parcels, corresponding to 2.82% of its 54,500 selected parcels. The expected sale-gap model had MAE $62,683, precision 40.78%, and 1,508 sale matches (2.77% coverage). Combined lagged risk had MAE $69,247, precision 35.71%, and 1,652 sale matches (3.03% coverage).

In 2020 at the 5% countywide budget, random draws averaged proxy MAE $80,387 and high-proxy precision 8.93%. The prior-neighborhood-gap score had MAE $71,513, precision 35.41%, and 1,748 sale matches (3.21% coverage). The expected sale-gap model had MAE $78,931, precision 36.26%, and 1,699 sale matches (3.12% coverage). Combined lagged risk had MAE $95,662 and precision 16.10%, with 1,795 sale matches (3.29% coverage). The relative order of strategies therefore changed across years.

The full table reports all seven deterministic strategies and random baselines at 5%, 15%, and 25%, both countywide and with township-proportional quotas: 96 rows total. Exact assignment counts are met in all cases. These results show that signal rankings can enrich a sale-gap proxy subset under these historical snapshots. Because only roughly 2–5% of selected parcels have eligible matched sales, the proxy estimates are highly conditional. High proxy discrepancies can still reflect sale selection and measurement, and there is no evidence here that human attention changes values or improves independent accuracy.

### 5.4 Geographic validation and distribution

The expected sale-gap model uses prior-year labels and township-excluded training folds. This guards against directly evaluating a township on its own training labels while testing a temporally subsequent year. It is a limited internal geographic holdout across the 38 township codes represented by the assessment extract. Targeted strategies also report township-cluster intervals. It does not validate transfer to a new jurisdiction, and geographic risk maps or Local Moran's I/Gi* statistics were not computed because validated parcel geometry and a defensible spatial-weights matrix were not part of the executed pipeline.

Township-proportional allocation results are reported separately from countywide ranking so that the effect of an allocation constraint is visible. These quotas guarantee representation proportional to eligible population, not equal error rates or equal review benefit. Census tract equity analyses were not run; no individual demographic attributes are inferred from geography.

## 6. Discussion

The strongest repeatable pattern in the demonstration is that lagged neighborhood discrepancy can identify a more sale-discrepant subset than random selection at the 5% budget in both years. Its advantage is not universal: signal performance and the combined score change across years, and proxy availability remains low. Thus the evidence supports testing neighborhood-level historical signals in a prospective, blinded pilot; it does not support replacing existing review decisions with this ranking or promising error correction.

A valid human-review evaluation must record the decision-time feature snapshot, assignment rule, reviewer action, time spent, reason codes, substantiation evidence, and final value. Review outcomes should be adjudicated against evidence independent of the ranking model and include a comparison group. A randomized or stepped-wedge design can estimate both the effect of being offered review and the effect of completed review, subject to compliance and spillover. The agency should reserve capacity for random audits to measure false negatives and prevent a self-reinforcing loop in which only model-selected cases receive labels.

Any operational score should expose its component signals, missingness, data age, and uncertainty. Conformal intervals are a possible uncertainty component only after calibration and coverage checks under temporal and spatial shifts; no conformal intervals were calculated here. Independent ensemble disagreement was unavailable and not implemented. Spatial autocorrelation methods require validated coordinates, spatial weights, and multiple-testing controls; they are proposed methods, not findings of this paper. Expected value of review requires measured review effects, error costs, and review effort; it is not estimated here.

## 7. Limitations

First, the source set is mixed: a current API snapshot and earlier sales export are combined with historical reconstructions. They are not equivalent to the missing immutable Phase 1 originals, and the results cannot be called an exact reproduction of earlier estimates. Second, sales are selective. The matched subset is a small fraction of each allocation, and transaction filters do not eliminate unobserved differences in timing, condition, financing, or sale selection. Third, the discrepancy label is not an adjudicated error. Fourth, stage comparisons do not isolate desk review or other interventions. Fifth, only two years support the allocation demonstration. Sixth, time and reviewer outcome data are absent, so review efficiency, substantiated errors per 100 reviews, and causal benefits cannot be evaluated. Seventh, no validated geospatial geometry/weights or executed ACS join supports local spatial autocorrelation or demographic equity conclusions. Eighth, 2021–2026 stage analysis, appeals analysis, permits analysis, conformal calibration, model disagreement, and value-of-information estimates remain outside the validated empirical scope.

## 8. Conclusion

TRACE-HR provides a reproducible framework for comparing parcel prioritization strategies under exact review-capacity budgets. In this Cook County demonstration, lagged neighborhood discrepancy signals enriched the subsequent sale-price-discrepancy proxy subset relative to random selection in 2019 and 2020 at the 5% countywide budget. That result is conditional on selected, filtered sales and does not show that human review improves automated valuations. The appropriate next step is a prospective evaluation with complete historical inputs, independent error adjudication, reviewer-effort measures, and random audit capacity.

## References

Alon-Barkat, S., & Busuioc, M. (2023). Human–AI interactions in public sector decision making: “Automation bias” and “selective adherence” to algorithmic advice. *Journal of Public Administration Research and Theory, 33*(1), 153–169. https://doi.org/10.1093/jopart/muac007

Avenancio-León, C., & Howard, T. (2022). The assessment gap: Racial inequalities in property taxation. *The Quarterly Journal of Economics, 137*(3), 1383–1434. https://doi.org/10.1093/qje/qjac009

International Association of Assessing Officers. (2025). *Standard on mass appraisal of real property* (revised 2025). https://www.iaao.org/wp-content/uploads/Standard_on_Mass_Appraisal.pdf

McMillen, D. P., & Singh, R. (2020). Assessment regressivity and property taxation. *The Journal of Real Estate Finance and Economics, 60*, 155–169. https://doi.org/10.1007/s11146-019-09715-x

Roberts, D. R., Bahn, V., Ciuti, S., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography, 40*(8), 913–929. https://doi.org/10.1111/ecog.02881

Steurer, M., Hill, R. J., & Pfeifer, N. (2021). Metrics for evaluating the performance of machine learning based automated valuation models. *Journal of Property Research, 38*(2), 99–129. https://doi.org/10.1080/09599916.2020.1858937

## Data and code availability

The analysis code, synthetic tests, aggregate outputs, and provenance records are in the accompanying research package. Source data are not redistributed because they are large and may contain parcel-level information. See `REPRODUCTION_GUIDE.md` and `trace_hr/SOURCE_PROVENANCE.csv` for retrieval locations, versions, and checksums. The artifact can reproduce the reported run only when the corresponding source files are obtained and pass the recorded checks.

## Ethics and privacy

The paper reports aggregate metrics only and does not publish parcel-level ranking outputs or personal information. Neighborhood and township summaries are not used to infer an individual resident's demographic characteristics. A production review system would require governance, access controls, appeal safeguards, monitoring, and an independently evaluated impact protocol.
