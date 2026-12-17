#!/usr/bin/env python3
"""Reproduce TRACE-HR descriptive and sale-proxy allocation analyses.

Inputs are read-only source files. Outputs contain aggregate results only; no
parcel identifiers, transaction parties, or parcel-level queue are exported.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RESIDENTIAL_CLASSES = {*(str(i) for i in range(202, 213)), "234", "278", "295"}
ASSESSED_SHA256 = "3e284cad108923d6f633f3026f9ff6adbb92b6c3f78a86654306bd53f2f4fa48"
SALES_SHA256 = "dd7bb2d58b9c833c8954ca0424a542cb136044db9820c07aa28c49a02c0fe313"
COHORT2019_SHA256 = "76cb8216e413be79092f59d194efad73c603a73c6a56d0f46d9995ec400441ee"
COVID2020_SHA256 = "60fa4b8f078212aeefaa96b0306178d8edd6587aaabf895f8a3d097d4e039f7e"
SEED = 3102026
TARGET_YEARS = (2019, 2020)
FEATURES = [
    "prior_value_jump_pct",
    "prior_sale_error_pct",
    "prior_neighborhood_error_pct",
    "inverse_comparable_density",
    "prior_stage_disagreement_pct",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def exact_budget(n: int, fraction: float) -> int:
    if n < 0 or not 0 < fraction <= 1:
        raise ValueError("Require n >= 0 and 0 < fraction <= 1")
    return math.ceil(n * fraction)


def stable_tie_key(year: int, pin: str, seed: int = SEED) -> str:
    return hashlib.sha256(f"{seed}|{year}|{pin}".encode()).hexdigest()


def rank_select(frame: pd.DataFrame, score_col: str, k: int, year: int, seed: int = SEED) -> np.ndarray:
    """Select exactly k full-population rows; missing scores rank below observed."""
    if not 0 <= k <= len(frame):
        raise ValueError("Budget outside eligible population")
    score = pd.to_numeric(frame[score_col], errors="coerce").to_numpy(dtype=float)
    score = np.where(np.isfinite(score), score, -np.inf)
    ties = frame["__tie_key"].to_numpy() if "__tie_key" in frame else np.fromiter((stable_tie_key(year, x, seed) for x in frame["pin"].astype(str)), dtype=object)
    order = np.lexsort((ties, -score))
    return order[:k]


def rank_select_positions(frame: pd.DataFrame, score_col: str, positions: np.ndarray, k: int) -> np.ndarray:
    scores = pd.to_numeric(frame[score_col], errors="coerce").to_numpy(dtype=float)[positions]
    scores = np.where(np.isfinite(scores), scores, -np.inf)
    ties = frame["__tie_key"].to_numpy()[positions]
    return positions[np.lexsort((ties, -scores))[:k]]


def hamilton_quotas(groups: pd.Series, k: int) -> dict[str, int]:
    """Population-proportional integer quotas summing exactly to k."""
    counts = groups.fillna("__MISSING__").astype(str).value_counts().sort_index()
    raw = counts.astype(float) * k / len(groups)
    quota = np.floor(raw).astype(int)
    remainder = k - int(quota.sum())
    order = sorted(counts.index, key=lambda g: (-(raw[g] - quota[g]), str(g)))
    for group in order[:remainder]:
        quota[group] += 1
    result = {str(g): int(quota[g]) for g in counts.index}
    assert sum(result.values()) == k
    return result


def stable_random_select(frame: pd.DataFrame, k: int, year: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed + year)
    return rng.choice(len(frame), size=k, replace=False)


def _verify(path: Path, expected: str) -> str:
    observed = sha256_file(path)
    if observed != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}: {observed}")
    return observed


def load_assessments(path: Path) -> tuple[pd.DataFrame, dict]:
    required = ["pin", "year", "class", "township_code", "township_name", "nbhd", "mailed_tot", "certified_tot", "board_tot"]
    parts = []
    for chunk in pd.read_csv(path, usecols=required, dtype={"pin": "string", "class": "string", "township_code": "string", "township_name": "string", "nbhd": "string"}, chunksize=250_000, low_memory=False):
        year = pd.to_numeric(chunk["year"], errors="coerce")
        keep = year.between(2016, 2020) & chunk["class"].str.zfill(3).isin(RESIDENTIAL_CLASSES)
        chunk = chunk.loc[keep].copy()
        if chunk.empty:
            continue
        chunk["year"] = year.loc[keep].astype("int16")
        chunk["class"] = chunk["class"].str.zfill(3)
        chunk["township_code"] = chunk["township_code"].str.zfill(2)
        for col in ("mailed_tot", "certified_tot", "board_tot"):
            chunk[col] = pd.to_numeric(chunk[col], errors="coerce") * 10.0
        chunk = chunk.rename(columns={"mailed_tot": "mailed", "certified_tot": "certified", "board_tot": "board"})
        parts.append(chunk[required[:-3] + ["mailed", "certified", "board"]])
    df = pd.concat(parts, ignore_index=True)
    if df["pin"].isna().any() or not df["pin"].str.len().eq(14).all():
        raise ValueError("Assessed-values PINs must be nonmissing 14-character strings")
    dup = int(df.duplicated(["pin", "year"]).sum())
    if dup:
        raise ValueError(f"Duplicate assessed PIN/year rows: {dup}")
    years = {str(y): int(n) for y, n in df.groupby("year").size().items()}
    expected_years = {"2016": 1089205, "2017": 1089448, "2018": 1089697, "2019": 1090000, "2020": 1090169}
    if years != expected_years:
        raise ValueError(f"Unexpected assessed annual counts: {years}")
    for col in ("class", "township_code", "township_name", "nbhd"):
        df[col] = df[col].astype("category")
    return df, {"rows_by_year": years, "duplicate_pin_year": dup, "township_codes": int(df.township_code.nunique(dropna=True)), "missing_by_field": {c: int(df[c].isna().sum()) for c in df.columns}}


def load_sales(path: Path) -> tuple[pd.DataFrame, dict, int]:
    use = ["pin", "year", "township_code", "neighborhood_code", "class", "sale_date", "sale_price", "sale_deed_type", "is_multisale", "num_parcels_sale", "sale_type", "sale_filter_same_sale_within_365", "sale_filter_less_than_10k", "sale_filter_deed_type", "row_id"]
    flow = {k: 0 for k in ["all_rows", "date_in_2017_2020", "residential_class", "warranty_or_trustee", "single_parcel", "not_repeat_sale", "at_least_10000", "not_deed_filtered", "not_land_only"]}
    parts = []
    source_year_mismatches = 0
    for chunk in pd.read_csv(path, usecols=use, dtype="string", chunksize=200_000, low_memory=False):
        flow["all_rows"] += len(chunk)
        chunk["sale_date_parsed"] = pd.to_datetime(chunk["sale_date"], errors="coerce", format="mixed")
        chunk["sale_year"] = chunk["sale_date_parsed"].dt.year
        requested = chunk["sale_year"].between(2017, 2020)
        q = chunk.loc[requested].copy()
        flow["date_in_2017_2020"] += len(q)
        source_year_mismatches += int((pd.to_numeric(q["year"], errors="coerce") != q["sale_year"]).sum())
        q = q[q["class"].str.zfill(3).isin(RESIDENTIAL_CLASSES)].copy()
        flow["residential_class"] += len(q)
        q = q[q["sale_deed_type"].str.lower().isin(["warranty", "trustee"])].copy()
        flow["warranty_or_trustee"] += len(q)
        q = q[(q["is_multisale"].str.lower() == "false") & (pd.to_numeric(q["num_parcels_sale"], errors="coerce") == 1)].copy()
        flow["single_parcel"] += len(q)
        q = q[q["sale_filter_same_sale_within_365"].str.lower() == "false"].copy()
        flow["not_repeat_sale"] += len(q)
        q["sale_price_num"] = pd.to_numeric(q["sale_price"].str.replace(r"[$,]", "", regex=True), errors="coerce")
        q = q[(q["sale_filter_less_than_10k"].str.lower() == "false") & (q["sale_price_num"] >= 10_000)].copy()
        flow["at_least_10000"] += len(q)
        q = q[q["sale_filter_deed_type"].str.lower() == "false"].copy()
        flow["not_deed_filtered"] += len(q)
        q = q[q["sale_type"].fillna("").str.upper() != "LAND"].copy()
        flow["not_land_only"] += len(q)
        q["pin"] = q["pin"].str.strip()
        q["class"] = q["class"].str.zfill(3)
        q["township_code"] = q["township_code"].str.zfill(2)
        q["nbhd"] = q["neighborhood_code"]
        parts.append(q[["pin", "sale_year", "sale_date_parsed", "sale_price_num", "township_code", "class", "nbhd", "row_id"]].rename(columns={"sale_price_num": "sale_price", "sale_date_parsed": "sale_date"}))
    sales = pd.concat(parts, ignore_index=True)
    sales["row_id_num"] = pd.to_numeric(sales["row_id"], errors="coerce")
    sales = sales.sort_values(["sale_date", "row_id_num"], kind="mergesort").drop_duplicates(["pin", "sale_year"], keep="last")
    if not sales["pin"].str.len().eq(14).all():
        raise ValueError("Filtered sales include non-14-character PIN")
    dup = int(sales.duplicated(["pin", "sale_year"]).sum())
    if dup:
        raise ValueError(f"Duplicate latest sale PIN/year rows: {dup}")
    return sales.drop(columns=["row_id_num", "row_id"]), flow, source_year_mismatches


def ratio_metrics(values: np.ndarray, prices: np.ndarray) -> dict:
    ok = np.isfinite(values) & np.isfinite(prices) & (values > 0) & (prices > 0)
    v, s = values[ok].astype(float), prices[ok].astype(float)
    if not len(v):
        return {"n": 0}
    ratio = v / s
    median_ratio = float(np.median(ratio))
    abs_error = np.abs(v - s)
    x = np.log2(0.5 * (v / median_ratio) + 0.5 * s)
    y = (ratio - median_ratio) / median_ratio
    prb = float(np.polyfit(x, y, 1)[0]) if len(v) > 1 else float("nan")
    return {
        "n": int(len(v)), "mae_dollars": float(abs_error.mean()), "median_absolute_error_dollars": float(np.median(abs_error)),
        "mape_percent": float(np.mean(abs_error / s) * 100), "median_assessment_sale_ratio": median_ratio,
        "cod_percent": float(100 * np.mean(np.abs(ratio - median_ratio)) / median_ratio),
        "prd": float(np.mean(ratio) / (v.sum() / s.sum())), "prb": prb,
    }


def movement_summary(df: pd.DataFrame, a: str, b: str, label: str, year: int) -> dict:
    q = df[[a, b]].dropna()
    q = q[(q[a] > 0) & (q[b] > 0)]
    delta = q[b].to_numpy(float) - q[a].to_numpy(float)
    return {
        "year": year, "comparison": label, "n_paired": int(len(delta)),
        "mean_signed_change_dollars": float(np.mean(delta)) if len(delta) else None,
        "median_signed_change_dollars": float(np.median(delta)) if len(delta) else None,
        "mean_absolute_stage_movement_dollars": float(np.mean(np.abs(delta))) if len(delta) else None,
        "increased_over_10_dollars_pct": float(np.mean(delta > 10) * 100) if len(delta) else None,
        "decreased_over_10_dollars_pct": float(np.mean(delta < -10) * 100) if len(delta) else None,
        "within_10_dollars_pct": float(np.mean(np.abs(delta) <= 10) * 100) if len(delta) else None,
        "interpretation": "Descriptive movement between published stages; does not identify human-review effect.",
    }


def paired_stage_summary(df: pd.DataFrame, before: str, after: str, price: str, year: int, label: str, seed: int) -> dict:
    q = df[[before, after, price, "township_name"]].dropna()
    q = q[(q[before] > 0) & (q[after] > 0) & (q[price] > 0)]
    e0 = np.abs(q[before].to_numpy(float) - q[price].to_numpy(float))
    e1 = np.abs(q[after].to_numpy(float) - q[price].to_numpy(float))
    delta = e0 - e1
    improved, worsened = delta > 0.01, delta < -0.01
    rng = np.random.default_rng(seed + year)
    row_boot = np.array([np.mean(delta[rng.integers(0, len(delta), len(delta))]) for _ in range(1000)]) if len(delta) else np.array([])
    groups = {str(k): delta[q["township_name"].astype("string").fillna("__MISSING__").eq(str(k)).to_numpy()] for k in q["township_name"].astype("string").fillna("__MISSING__").unique()}
    keys = np.array(list(groups), dtype=object)
    cluster_boot = []
    if len(keys) > 1:
        for _ in range(1000):
            picked = rng.choice(keys, len(keys), replace=True)
            cluster_boot.append(float(np.concatenate([groups[k] for k in picked]).mean()))
    return {
        "year": year, "comparison": label, "n_paired": int(len(delta)),
        "before_mae_dollars": float(e0.mean()) if len(e0) else None, "after_mae_dollars": float(e1.mean()) if len(e1) else None,
        "mean_error_reduction_dollars": float(delta.mean()) if len(delta) else None,
        "mean_error_reduction_percent": float(delta.mean() / e0.mean() * 100) if len(delta) and e0.mean() else None,
        "median_error_reduction_dollars": float(np.median(delta)) if len(delta) else None,
        "improved_pct": float(improved.mean() * 100) if len(delta) else None,
        "worsened_pct": float(worsened.mean() * 100) if len(delta) else None,
        "unchanged_pct": float((~improved & ~worsened).mean() * 100) if len(delta) else None,
        "row_bootstrap_95ci_low": float(np.quantile(row_boot, .025)) if len(row_boot) else None,
        "row_bootstrap_95ci_high": float(np.quantile(row_boot, .975)) if len(row_boot) else None,
        "township_clusters": int(len(keys)),
        "township_bootstrap_95ci_low": float(np.quantile(cluster_boot, .025)) if cluster_boot else None,
        "township_bootstrap_95ci_high": float(np.quantile(cluster_boot, .975)) if cluster_boot else None,
        "interpretation": "Observational paired stage contrast among sale-matched parcels; not a causal human-review effect.",
    }


def prior_feature_frame(year: int, assessed: pd.DataFrame, sales: pd.DataFrame) -> pd.DataFrame:
    current = assessed.loc[assessed.year.eq(year)].copy()
    prior = assessed.loc[assessed.year.eq(year - 1), ["pin", "class", "township_code", "township_name", "nbhd", "mailed", "certified", "board"]].copy()
    prior2 = assessed.loc[assessed.year.eq(year - 2), ["pin", "mailed", "certified", "board"]].copy()
    prior = prior.merge(prior2, on="pin", how="left", suffixes=("_p1", "_p2"), validate="one_to_one")
    prev_sales = sales.loc[sales.sale_year.eq(year - 1), ["pin", "sale_price", "township_code", "class"]].rename(columns={"sale_price": "prior_sale_price", "township_code": "sale_township_code", "class": "sale_class"})
    prior = prior.merge(prev_sales, on="pin", how="left", validate="one_to_one")
    prior_key_valid = prior["class"].astype("string").eq(prior["sale_class"].astype("string")) & prior.township_code.astype("string").eq(prior.sale_township_code.astype("string"))
    prior.loc[~prior_key_valid, "prior_sale_price"] = np.nan
    prior["prior_sale_error_pct"] = np.abs(prior.mailed_p1 - prior.prior_sale_price) / prior.prior_sale_price
    prior["prior_value_jump_pct"] = np.abs(prior.mailed_p1 - prior.mailed_p2) / prior.mailed_p2.where(prior.mailed_p2 > 0)
    prior["prior_stage_disagreement_pct"] = np.abs(prior.certified_p1 - prior.mailed_p1) / prior.mailed_p1.where(prior.mailed_p1 > 0)
    prior["__area"] = prior.township_code.astype("string").fillna("__MISSING__") + "|" + prior.nbhd.astype("string").fillna("__MISSING__")
    prior["__abs_error_pct"] = prior["prior_sale_error_pct"]
    area = prior.groupby("__area", observed=True).agg(
        prior_neighborhood_error_pct=("__abs_error_pct", "mean"),
        neighborhood_parcels=("pin", "size"),
        neighborhood_sales=("prior_sale_price", "count"),
    )
    area["comparable_density"] = area.neighborhood_sales / area.neighborhood_parcels
    prior = prior.join(area[["prior_neighborhood_error_pct", "comparable_density"]], on="__area")
    prior["inverse_comparable_density"] = 1.0 / (prior["comparable_density"] + 1e-6)
    lag_cols = ["pin", "township_code", "township_name", "nbhd", "prior_value_jump_pct", "prior_sale_error_pct", "prior_neighborhood_error_pct", "inverse_comparable_density", "prior_stage_disagreement_pct"]
    features = prior[lag_cols]
    current = current.merge(features, on="pin", how="left", suffixes=("", "_prior"), validate="one_to_one")
    current["township_code"] = current["township_code"].astype("string").fillna("__MISSING__")
    current["township_name"] = current["township_name"].astype("string").fillna("__MISSING__")
    current["__area"] = current["township_code"].astype(str) + "|" + current["nbhd"].astype("string").fillna("__MISSING__").astype(str)
    current_sale = sales.loc[sales.sale_year.eq(year), ["pin", "sale_price", "township_code", "class"]].rename(columns={"sale_price": "current_sale_price", "township_code": "sale_township_code", "class": "sale_class"})
    current = current.merge(current_sale, on="pin", how="left", validate="one_to_one")
    current["sale_key_match"] = current.current_sale_price.notna() & current["class"].astype("string").eq(current.sale_class.astype("string")) & current.township_code.eq(current.sale_township_code.astype("string").fillna("__MISSING__"))
    current.loc[~current.sale_key_match, "current_sale_price"] = np.nan
    current["sale_abs_error_dollars"] = np.abs(current.mailed - current.current_sale_price)
    current["sale_abs_error_pct"] = current.sale_abs_error_dollars / current.current_sale_price
    current["sale_log_error"] = np.log1p(current.sale_abs_error_pct.clip(lower=0))
    return current


def add_model_scores(frames: dict[int, pd.DataFrame]) -> None:
    """Temporal train on y-1, geographic leave-one-township-out on y."""
    for test_year in (2019, 2020):
        train = frames[test_year - 1]
        test = frames[test_year]
        test["expected_sale_gap_loto"] = np.nan
        for held in sorted(test.township_code.astype(str).unique()):
            train_fold = train.loc[(train.township_code.astype(str) != held) & train.sale_log_error.notna()].copy()
            test_mask = test.township_code.astype(str).eq(held)
            if len(train_fold) < 100 or not test_mask.any():
                continue
            x_train = np.log1p(train_fold[FEATURES].clip(lower=0))
            x_test = np.log1p(test.loc[test_mask, FEATURES].clip(lower=0))
            model = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(), Ridge(alpha=1.0))
            model.fit(x_train, train_fold.sale_log_error.to_numpy(float))
            test.loc[test_mask, "expected_sale_gap_loto"] = model.predict(x_test)


def percentile_score(s: pd.Series) -> pd.Series:
    x = pd.to_numeric(s, errors="coerce")
    return x.rank(method="average", pct=True)


def add_ranking_scores(frame: pd.DataFrame) -> pd.DataFrame:
    d = frame.copy()
    d["prior_value_jump_rank"] = percentile_score(d.prior_value_jump_pct)
    d["prior_sale_error_rank"] = percentile_score(d.prior_sale_error_pct)
    d["neighborhood_error_rank"] = percentile_score(d.prior_neighborhood_error_pct)
    d["low_comparable_support_rank"] = percentile_score(d["inverse_comparable_density"])
    d["stage_disagreement_rank"] = percentile_score(d.prior_stage_disagreement_pct)
    comps = ["prior_value_jump_rank", "prior_sale_error_rank", "neighborhood_error_rank", "low_comparable_support_rank", "stage_disagreement_rank"]
    d["combined_lagged_risk_rank"] = d[comps].mean(axis=1, skipna=True)
    return d


def allocate_local(frame: pd.DataFrame, score_col: str, k: int, year: int, seed: int = SEED, random: bool = False, group_indices: dict | None = None, quotas: dict | None = None) -> np.ndarray:
    if "__tie_key" not in frame:
        frame = frame.copy()
        frame["__tie_key"] = [stable_tie_key(year, pin, seed) for pin in frame.pin.astype(str)]
    groups = frame.township_code.fillna("__MISSING__").astype(str)
    if group_indices is None:
        group_indices = {str(g): np.asarray(ix, dtype=int) for g, ix in frame.groupby(groups, sort=True).indices.items()}
    if quotas is None:
        quotas = hamilton_quotas(groups, k)
    chosen = []
    rng = np.random.default_rng(seed + year)
    for group in sorted(quotas):
        n = quotas[group]
        if n == 0:
            continue
        idx = group_indices[group]
        if random:
            chosen.extend(rng.choice(idx, size=n, replace=False).tolist())
        else:
            chosen.extend(rank_select_positions(frame, score_col, idx, n).tolist())
    if len(chosen) != k:
        raise AssertionError(f"Township allocation selected {len(chosen)}, expected {k}")
    return np.asarray(chosen, dtype=int)


def metric_for_selection(frame: pd.DataFrame, selected: np.ndarray, threshold: float) -> dict:
    s = frame.iloc[selected]
    labels = s.current_sale_price.notna().to_numpy()
    obs = s.loc[labels]
    if len(obs):
        err = obs.sale_abs_error_dollars.to_numpy(float)
        pct = obs.sale_abs_error_pct.to_numpy(float)
        high = obs["high_proxy_label"].to_numpy(dtype=bool) if "high_proxy_label" in obs else pct >= threshold
        precision = float(high.mean())
        all_high = int(frame["high_proxy_label"].sum()) if "high_proxy_label" in frame else int((frame.loc[frame.current_sale_price.notna(), "sale_abs_error_pct"] >= threshold).sum())
        all_obs_n = int(frame.current_sale_price.notna().sum())
        recall = float(high.sum() / all_high) if all_high else float("nan")
        selected_low = int((~high).sum())
        all_low = int(all_obs_n - all_high)
        fpr = float(selected_low / all_low) if all_low else float("nan")
        mae = float(err.mean())
        medae = float(np.median(err))
        mape = float(pct.mean() * 100)
    else:
        precision = recall = fpr = mae = medae = mape = float("nan")
    return {
        "selected_count": int(len(s)), "sale_matched_count": int(len(obs)),
        "sale_match_coverage_pct": float(100 * len(obs) / len(s)) if len(s) else 0.0,
        "sale_proxy_mae_dollars": mae, "sale_proxy_median_ae_dollars": medae, "sale_proxy_mape_pct": mape,
        "high_proxy_precision": precision, "high_proxy_recall": recall, "false_positive_rate": fpr,
        "observed_sale_gap_dollars_per_100_assigned_slots": float(obs.sale_abs_error_dollars.sum() / len(s) * 100) if len(s) else float("nan"),
    }


def township_bootstrap(frame: pd.DataFrame, selected: np.ndarray, threshold: float, seed: int, reps: int = 1000) -> dict:
    selected_mask = np.zeros(len(frame), dtype=bool)
    selected_mask[selected] = True
    groups = frame.township_code.fillna("__MISSING__").astype(str)
    group_indices = {str(g): np.asarray(ix, dtype=int) for g, ix in frame.groupby(groups, sort=True).indices.items()}
    townships = sorted(group_indices)
    by = {}
    for town in townships:
        idx = group_indices[town]
        sel = idx[selected_mask[idx]]
        if not len(sel):
            by[town] = (0, 0.0, 0, 0, 0, 0)
            continue
        s = frame.iloc[sel]
        obs = s.loc[s.current_sale_price.notna()]
        err = obs.sale_abs_error_dollars.to_numpy(float)
        high = obs["high_proxy_label"].to_numpy(dtype=bool) if "high_proxy_label" in obs else obs.sale_abs_error_pct.to_numpy(float) >= threshold
        town_frame = frame.iloc[idx]
        all_obs_n = int(town_frame.current_sale_price.notna().sum())
        all_high = int(town_frame["high_proxy_label"].sum()) if "high_proxy_label" in frame else int((town_frame.loc[town_frame.current_sale_price.notna(), "sale_abs_error_pct"] >= threshold).sum())
        all_low = int(all_obs_n - all_high)
        by[town] = (len(obs), float(err.sum()), int(high.sum()), int(len(obs) - high.sum()), all_high, all_low)
    arr = np.array([by[t] for t in townships], dtype=float)
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(reps):
        pick = rng.integers(0, len(townships), len(townships))
        z = arr[pick].sum(axis=0)
        nobs, sumerr, selected_high, selected_low, all_high, all_low = z
        vals.append((sumerr / nobs if nobs else np.nan, selected_high / (selected_high + selected_low) if selected_high + selected_low else np.nan, selected_high / all_high if all_high else np.nan, selected_low / all_low if all_low else np.nan))
    vals = np.asarray(vals, float)
    q = np.nanquantile(vals, [0.025, 0.975], axis=0)
    return {name + suffix: float(q[i, j]) for j, name in enumerate(["sale_proxy_mae", "high_proxy_precision", "high_proxy_recall", "false_positive_rate"]) for i, suffix in enumerate(["_cluster_ci_low", "_cluster_ci_high"])}


def random_proxy_trials(frame: pd.DataFrame, k: int, threshold: float, draws: int, seed: int, quotas: dict | None = None, group_indices: dict | None = None) -> pd.DataFrame:
    """Monte Carlo random allocation in the full population via hypergeometric sampling."""
    if "high_proxy_label" not in frame:
        frame = frame.copy()
        frame["high_proxy_label"] = frame.current_sale_price.notna() & frame.sale_abs_error_pct.ge(threshold)
    if quotas is None:
        strata = {"__ALL__": np.arange(len(frame), dtype=int)}
        allocation = {"__ALL__": k}
    else:
        strata = group_indices or {str(g): np.asarray(ix, dtype=int) for g, ix in frame.groupby(frame.township_code.fillna("__MISSING__").astype(str), sort=True).indices.items()}
        allocation = quotas
    prepared = {}
    sold_all = frame.current_sale_price.notna().to_numpy()
    errors_all = frame.sale_abs_error_dollars.to_numpy(float)
    pct_all = frame.sale_abs_error_pct.to_numpy(float)
    high_all = frame.high_proxy_label.to_numpy(dtype=bool)
    for group, idx in strata.items():
        ix = np.asarray(idx, dtype=int)
        sold = sold_all[ix]
        prepared[group] = (
            int(len(ix)),
            errors_all[ix][sold],
            pct_all[ix][sold],
            high_all[ix][sold],
        )
    rng = np.random.default_rng(seed)
    records = []
    all_high = int(frame.high_proxy_label.sum())
    all_obs = int(frame.current_sale_price.notna().sum())
    for _ in range(draws):
        error_values, pct_values = [], []
        selected_high = selected_low = selected_observed = total_selected = 0
        for group, (n_total, sold_errors, sold_pct, sold_high) in prepared.items():
            quota = int(allocation.get(group, 0))
            if quota <= 0:
                continue
            n_obs = len(sold_errors)
            picked_observed = int(rng.hypergeometric(n_obs, n_total - n_obs, quota))
            total_selected += quota
            if picked_observed == 0:
                continue
            picked = rng.choice(n_obs, size=picked_observed, replace=False)
            selected_errors = sold_errors[picked]
            selected_pct = sold_pct[picked]
            error_values.extend(selected_errors)
            pct_values.extend(selected_pct)
            positive = int(sold_high[picked].sum())
            selected_high += positive
            selected_low += picked_observed - positive
            selected_observed += picked_observed
        records.append({
            "sale_proxy_mae_dollars": float(np.mean(error_values)) if error_values else np.nan,
            "sale_proxy_median_ae_dollars": float(np.median(error_values)) if error_values else np.nan,
            "sale_proxy_mape_pct": float(np.mean(pct_values) * 100) if pct_values else np.nan,
            "high_proxy_precision": float(selected_high / selected_observed) if selected_observed else np.nan,
            "high_proxy_recall": float(selected_high / all_high) if all_high else np.nan,
            "false_positive_rate": float(selected_low / (all_obs - all_high)) if all_obs > all_high else np.nan,
            "sale_match_coverage_pct": float(100 * selected_observed / total_selected) if total_selected else np.nan,
            "observed_sale_gap_dollars_per_100_assigned_slots": float(sum(error_values) / total_selected * 100) if total_selected else np.nan,
        })
    return pd.DataFrame(records)


def run_benchmarks(frames: dict[int, pd.DataFrame], draws: int, seed: int, outdir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    strategies = {
        "Prior value change": "prior_value_jump_pct",
        "Prior parcel sale gap": "prior_sale_error_pct",
        "Prior neighborhood sale gap": "prior_neighborhood_error_pct",
        "Low comparable-sale support": "inverse_comparable_density",
        "Prior stage disagreement": "prior_stage_disagreement_pct",
        "Combined lagged risk": "combined_lagged_risk_rank",
        "Expected sale-gap model, temporal and township holdout": "expected_sale_gap_loto",
    }
    benchmark_rows, township_rows, tier_rows = [], [], []
    for year in TARGET_YEARS:
        frame = add_ranking_scores(frames[year]).reset_index(drop=True)
        frame["__tie_key"] = [stable_tie_key(year, pin, seed) for pin in frame.pin.astype(str)]
        frame["value_tier"] = pd.qcut(frame.mailed, 4, labels=["Q1 lowest current-year mailed value", "Q2", "Q3", "Q4 highest current-year mailed value"], duplicates="drop")
        population_by_tier = frame.value_tier.value_counts(dropna=False)
        train = frames[year - 1]
        threshold = float(train.sale_abs_error_pct.dropna().quantile(.90))
        for pct in (.05, .15, .25):
            k = exact_budget(len(frame), pct)
            frame["high_proxy_label"] = frame.current_sale_price.notna() & frame.sale_abs_error_pct.ge(threshold)
            groups = frame.township_code.fillna("__MISSING__").astype(str)
            group_indices = {str(g): np.asarray(ix, dtype=int) for g, ix in frame.groupby(groups, sort=True).indices.items()}
            local_quotas = hamilton_quotas(groups, k)
            random_results = {
                "countywide": random_proxy_trials(frame, k, threshold, draws, seed + year + k),
                "township_proportional": random_proxy_trials(frame, k, threshold, draws, seed + year + k, quotas=local_quotas, group_indices=group_indices),
            }
            for scenario in ("countywide", "township_proportional"):
                random_metrics = random_results[scenario]
                rand_mean = random_metrics.mean(numeric_only=True).to_dict()
                benchmark_rows.append({
                    "year": year, "budget_pct": pct * 100, "budget_scenario": scenario,
                    "strategy": "Random baseline (repeated without replacement)", "eligible_population": len(frame), "selected_count": k,
                    "sale_proxy_high_threshold_pct_error_from_prior_year_p90": threshold * 100,
                    **{f"{key}_mean": value for key, value in rand_mean.items()},
                    "sale_proxy_mae_draw_ci_low": float(random_metrics.sale_proxy_mae_dollars.quantile(.025)),
                    "sale_proxy_mae_draw_ci_high": float(random_metrics.sale_proxy_mae_dollars.quantile(.975)),
                    "high_proxy_precision_draw_ci_low": float(random_metrics.high_proxy_precision.quantile(.025)),
                    "high_proxy_precision_draw_ci_high": float(random_metrics.high_proxy_precision.quantile(.975)),
                    "high_proxy_recall_draw_ci_low": float(random_metrics.high_proxy_recall.quantile(.025)),
                    "high_proxy_recall_draw_ci_high": float(random_metrics.high_proxy_recall.quantile(.975)),
                    "random_draws": draws, "seed": seed,
                    "endpoint": "Sale-price-discrepancy proxy among selected properties with filtered sales only; no human-review benefit or error correction claim.",
                })
                for strategy, score_col in strategies.items():
                    if score_col not in frame or not frame[score_col].notna().any():
                        continue
                    idx = rank_select(frame, score_col, k, year, seed) if scenario == "countywide" else allocate_local(frame, score_col, k, year, seed, group_indices=group_indices, quotas=local_quotas)
                    m = metric_for_selection(frame, idx, threshold)
                    m.update(township_bootstrap(frame, idx, threshold, seed + year + k))
                    random_mean = random_metrics.mean(numeric_only=True).to_dict()
                    row = {
                        "year": year, "budget_pct": pct * 100, "budget_scenario": scenario,
                        "strategy": strategy, "eligible_population": len(frame), "selected_count": k,
                        "sale_proxy_high_threshold_pct_error_from_prior_year_p90": threshold * 100,
                        **m,
                        "random_proxy_mae_mean": random_mean.get("sale_proxy_mae_dollars"),
                        "random_proxy_mae_draw_ci_low": float(random_metrics.sale_proxy_mae_dollars.quantile(.025)),
                        "random_proxy_mae_draw_ci_high": float(random_metrics.sale_proxy_mae_dollars.quantile(.975)),
                        "random_high_proxy_precision_mean": random_mean.get("high_proxy_precision"),
                        "random_precision_draw_ci_low": float(random_metrics.high_proxy_precision.quantile(.025)),
                        "random_precision_draw_ci_high": float(random_metrics.high_proxy_precision.quantile(.975)),
                        "random_recall_mean": random_mean.get("high_proxy_recall"),
                        "random_recall_draw_ci_low": float(random_metrics.high_proxy_recall.quantile(.025)),
                        "random_recall_draw_ci_high": float(random_metrics.high_proxy_recall.quantile(.975)),
                        "random_false_positive_rate_mean": random_mean.get("false_positive_rate"),
                        "random_draws": draws,
                        "seed": seed,
                        "endpoint": "Sale-price-discrepancy proxy among selected properties with filtered sales only; no human-review benefit or error correction claim.",
                    }
                    benchmark_rows.append(row)
                    chosen = frame.iloc[idx].copy()
                    chosen["strategy"] = strategy
                    chosen["budget_pct"] = pct * 100
                    chosen["budget_scenario"] = scenario
                    selected_by_tier = chosen.value_tier.value_counts(dropna=False)
                    for tier in population_by_tier.index:
                        township = chosen.loc[chosen.value_tier.eq(tier)]
                        tier_rows.append({"year": year, "budget_pct": pct * 100, "budget_scenario": scenario, "strategy": strategy, "value_tier": str(tier), "population_n": int(population_by_tier[tier]), "selected_n": int(selected_by_tier.get(tier, 0)), "population_share_pct": 100 * float(population_by_tier[tier]) / len(frame), "selected_share_pct": 100 * float(selected_by_tier.get(tier, 0)) / k, "selected_sale_match_n": int(township.current_sale_price.notna().sum())})
                    counts = frame.groupby("township_code", observed=True, dropna=False).agg(population_n=("pin", "size"), sales_n=("current_sale_price", "count")).reset_index()
                    selected_counts = frame.iloc[idx].groupby("township_code", observed=True, dropna=False).size()
                    counts["selected_n"] = counts.township_code.map(selected_counts).fillna(0).astype(int)
                    counts["year"] = year; counts["budget_pct"] = pct * 100; counts["budget_scenario"] = scenario; counts["strategy"] = strategy
                    counts["selection_rate_pct"] = counts.selected_n / counts.population_n * 100
                    township_rows.extend(counts.to_dict("records"))
    bench = pd.DataFrame(benchmark_rows)
    tiers = pd.DataFrame(tier_rows)
    towns = pd.DataFrame(township_rows)
    bench.to_csv(outdir / "allocation_benchmarks.csv", index=False)
    tiers.to_csv(outdir / "value_tier_allocation.csv", index=False)
    towns.to_csv(outdir / "township_allocation.csv", index=False)
    return bench, tiers, towns


def process_historical_reconstructions(assessed: pd.DataFrame, sales: pd.DataFrame, root: Path, outdir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    p19 = root / "publication_readiness/recovered_sources/socrata_exports/historical_cohorts/uqb9_2019_residential_stage_records.csv"
    p20 = root / "publication_readiness/recovered_sources/socrata_exports/sypz-gxn2_covid_adjustment.csv"
    _verify(p19, COHORT2019_SHA256)
    _verify(p20, COVID2020_SHA256)
    s19 = pd.read_csv(p19, dtype="string", low_memory=False)
    for c in ("model_result", "pipeline_result", "first_pass"):
        s19[c] = pd.to_numeric(s19[c], errors="coerce")
    s19["pin"] = s19.pin.str.strip()
    s19["class_key"] = s19["class"].str.zfill(3)
    s19["township_key"] = s19.town.str.zfill(2)
    a19 = assessed.loc[assessed.year.eq(2019)].copy()
    j19 = s19.merge(a19, left_on="pin", right_on="pin", how="inner", suffixes=("_archive", "_api"), validate="one_to_one")
    j19["class_match"] = j19.class_key.eq(j19["class_api"].astype("string"))
    j19["township_match"] = j19.township_key.eq(j19.township_code.astype("string"))
    j19 = j19.loc[j19.class_match & j19.township_match].copy()
    sale19 = sales.loc[sales.sale_year.eq(2019), ["pin", "sale_price", "sale_date", "township_code"]]
    d19 = j19.merge(sale19, on="pin", how="inner", suffixes=("_api", "_sale"), validate="one_to_one")
    d19 = d19.loc[(d19.township_code_api == d19.township_code_sale) & d19.pipeline_result.gt(0) & d19.first_pass.gt(0) & d19.sale_price.gt(0)].copy()
    p19summ = paired_stage_summary(d19.rename(columns={"township_name": "township_name"}), "pipeline_result", "first_pass", "sale_price", 2019, "Reconstructed pipeline to first-pass stage", SEED)
    p19summ.update({"reconstructed_cohort_rows": len(s19), "pin_class_township_match_rows": len(j19), "valid_sale_matched_rows": len(d19), "source_classification": "Official historical cohort reconstruction; not exact original archive bytes."})

    full20 = pd.read_csv(p20, dtype="string", low_memory=False)
    refs = full20["Reference"].value_counts(dropna=False).to_dict()
    cv = full20.loc[(full20["Reference"] == "2020 Modeling Pipeline") & (full20["Triad Name"].str.lower() == "south") & full20["Property Class"].str.zfill(3).isin(RESIDENTIAL_CLASSES)].copy()
    cv["pin10"] = cv["PIN10"].str.strip().str.zfill(10)
    cv["pin"] = cv["pin10"] + "0000"
    for c in ("Reference Value", "COVID-19 Adjustment", "Adjusted Value"):
        cv[c] = pd.to_numeric(cv[c], errors="coerce")
    cv["township_key"] = cv["Township Code"].str.zfill(2)
    a20 = assessed.loc[assessed.year.eq(2020)].copy()
    j20 = cv.merge(a20, on="pin", how="inner", suffixes=("_archive", "_api"), validate="one_to_one")
    j20["class_match"] = j20["Property Class"].str.zfill(3).eq(j20["class"].astype("string"))
    j20["township_match"] = j20["township_key"].eq(j20.township_code.astype("string"))
    j20 = j20.loc[j20.class_match & j20.township_match].copy()
    sale20 = sales.loc[sales.sale_year.eq(2020), ["pin", "sale_price", "sale_date", "township_code"]]
    d20 = j20.merge(sale20, on="pin", how="inner", suffixes=("_api", "_sale"), validate="one_to_one")
    d20 = d20.loc[(d20.township_code_api == d20.township_code_sale) & d20["Reference Value"].gt(0) & d20["Adjusted Value"].gt(0) & d20.sale_price.gt(0)].copy()
    p20summ = paired_stage_summary(d20.assign(pipeline=d20["Reference Value"], adjusted=d20["Adjusted Value"]), "pipeline", "adjusted", "sale_price", 2020, "COVID formula adjustment to adjusted value", SEED)
    p20summ.update({"reconstructed_cohort_rows": len(cv), "selected_missing_reference_value": int(cv["Reference Value"].isna().sum()), "selected_missing_adjusted_value": int(cv["Adjusted Value"].isna().sum()), "pin_class_township_match_rows": len(j20), "valid_sale_matched_rows": len(d20), "reference_category_counts": json.dumps({str(k): int(v) for k, v in refs.items()}, sort_keys=True), "source_classification": "Official historical replication reconstruction; not exact original archive bytes. COVID adjustment is formula-based and is not a desk-review treatment effect."})
    rows = pd.DataFrame([p19summ, p20summ])
    rows.to_csv(outdir / "reconstructed_stage_comparisons.csv", index=False)
    return rows, pd.DataFrame([{"year": 2019, "archive_rows": len(s19), "api_exact_pin_join": int(s19.pin.isin(a19.pin).sum()), "valid_key_join": len(j19), "valid_sale_match": len(d19), "duplicates_by_pin_archive": int(s19.pin.duplicated().sum())}, {"year": 2020, "archive_rows": len(cv), "api_exact_pin_join": int(cv.pin.isin(a20.pin).sum()), "valid_key_join": len(j20), "valid_sale_match": len(d20), "duplicates_by_pin_archive": int(cv.pin.duplicated().sum())}])


def make_figures(metrics: pd.DataFrame, bench: pd.DataFrame, outdir: Path) -> None:
    stage = metrics.loc[metrics.stage.isin(["mailed", "certified", "board"])].copy()
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    for name, g in stage.groupby("stage"):
        ax.plot(g.year, g.mae_dollars / 1000, marker="o", label=name.title())
    ax.set(title="Sale-price discrepancy by published assessment stage", xlabel="Assessment year", ylabel="MAE among filtered, matched sales ($ thousands)")
    ax.legend(frameon=False); ax.grid(axis="y", alpha=.25); fig.tight_layout(); fig.savefig(outdir / "stage_proxy_mae.png", dpi=180); plt.close(fig)
    pick = bench.loc[(bench.budget_scenario == "township_proportional") & bench.strategy.isin(["Prior value change", "Prior parcel sale gap", "Prior neighborhood sale gap", "Combined lagged risk", "Expected sale-gap model, temporal and township holdout"])].copy()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=False)
    for ax, year in zip(axes, TARGET_YEARS):
        g = pick[pick.year.eq(year)]
        for strategy, h in g.groupby("strategy"):
            ax.plot(h.budget_pct, h.high_proxy_precision * 100, marker="o", label=strategy)
        ax.set(title=str(year), xlabel="Eligible-population budget (%)", ylabel="Precision for high sale-gap proxy (%)")
        ax.grid(alpha=.25)
    axes[-1].legend(frameon=False, fontsize=7, bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.suptitle("Township-proportional allocation: proxy precision at fixed budgets")
    fig.tight_layout(); fig.savefig(outdir / "allocation_proxy_precision.png", dpi=180, bbox_inches="tight"); plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--assessed", type=Path, required=True)
    parser.add_argument("--sales", type=Path, required=True)
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent / "results")
    parser.add_argument("--draws", type=int, default=500)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    assessed_hash = _verify(args.assessed, ASSESSED_SHA256)
    sales_hash = _verify(args.sales, SALES_SHA256)
    assessed, assessed_qc = load_assessments(args.assessed)
    sales, filter_flow, source_year_mismatches = load_sales(args.sales)
    sales_by_year = {str(y): int(n) for y, n in sales.groupby("sale_year").size().items()}
    if {"2017", "2018", "2019", "2020"} - set(sales_by_year):
        raise ValueError(f"Missing filtered sales year in 2017-2020: {sales_by_year}")
    assessed["year"] = assessed.year.astype(int)

    stage_rows = []
    for year in range(2016, 2021):
        g = assessed.loc[assessed.year.eq(year)]
        for a, b, label in [("mailed", "certified", "mailed_to_certified"), ("certified", "board", "certified_to_board"), ("mailed", "board", "mailed_to_board")]:
            stage_rows.append(movement_summary(g, a, b, label, year))
    stage_movement = pd.DataFrame(stage_rows)
    stage_movement.to_csv(args.output_dir / "assessment_stage_movement.csv", index=False)

    value_metrics = []
    township_metrics, tier_metrics = [], []
    frames = {}
    for year in (2018, 2019, 2020):
        a = assessed.loc[assessed.year.eq(year)].copy()
        sy = sales.loc[sales.sale_year.eq(year), ["pin", "sale_price", "township_code", "class"]]
        m = a.merge(sy, on="pin", how="inner", suffixes=("_assessment", "_sale"), validate="one_to_one")
        m["key_valid"] = m["class_assessment"].astype("string").eq(m["class_sale"].astype("string")) & m["township_code_assessment"].astype("string").eq(m["township_code_sale"].astype("string"))
        m = m.loc[m.key_valid & m.sale_price.gt(0)].copy()
        for stage in ("mailed", "certified", "board"):
            row = {"year": year, "stage": stage, "source_classification": "current API snapshot; historical year records, not original Phase 1 snapshot", **ratio_metrics(m[stage].to_numpy(float), m.sale_price.to_numpy(float))}
            value_metrics.append(row)
        m["value_tier"] = pd.qcut(m.mailed, 4, labels=["Q1 lowest", "Q2", "Q3", "Q4 highest"], duplicates="drop")
        for tier, g in m.groupby("value_tier", observed=True):
            tier_metrics.append({"year": year, "value_tier": str(tier), **ratio_metrics(g.mailed.to_numpy(float), g.sale_price.to_numpy(float))})
        for town, g in m.groupby("township_name", observed=True, dropna=False):
            township_metrics.append({"year": year, "township": str(town), **ratio_metrics(g.mailed.to_numpy(float), g.sale_price.to_numpy(float))})
        frames[year] = prior_feature_frame(year, assessed, sales)

    metrics = pd.DataFrame(value_metrics)
    metrics.to_csv(args.output_dir / "sale_proxy_accuracy_by_stage.csv", index=False)
    pd.DataFrame(tier_metrics).to_csv(args.output_dir / "sale_proxy_accuracy_by_value_tier.csv", index=False)
    pd.DataFrame(township_metrics).to_csv(args.output_dir / "sale_proxy_accuracy_by_township.csv", index=False)
    for year in (2019, 2020):
        for col in ["prior_value_jump_pct", "prior_sale_error_pct", "prior_neighborhood_error_pct", "inverse_comparable_density", "prior_stage_disagreement_pct"]:
            frames[year][col + "_coverage_pct"] = float(frames[year][col].notna().mean() * 100)

    hist_rows, hist_join = process_historical_reconstructions(assessed, sales, args.project_root, args.output_dir)
    hist_join.to_csv(args.output_dir / "historical_reconstruction_join_quality.csv", index=False)
    add_model_scores(frames)
    bench, tier_alloc, township_alloc = run_benchmarks(frames, args.draws, args.seed, args.output_dir)
    make_figures(metrics, bench, args.output_dir)
    metadata = {
        "analysis_name": "TRACE-HR sale-price-discrepancy prioritization evaluation",
        "run_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__,
        "scikit_learn": __import__("sklearn").__version__,
        "inputs": [
            {"dataset": args.assessed.name, "classification": "current API snapshot substitute", "rows": 5448519, "bytes": args.assessed.stat().st_size, "sha256": assessed_hash},
            {"dataset": args.sales.name, "classification": "verified earlier sales snapshot, not Dec. 10 snapshot", "rows": 2716366, "bytes": args.sales.stat().st_size, "sha256": sales_hash},
            {"dataset": "uqb9_2019_residential_stage_records.csv", "classification": "official historical reconstruction", "rows": 293584, "sha256": COHORT2019_SHA256},
            {"dataset": "sypz-gxn2_covid_adjustment.csv", "classification": "official historical reconstruction", "rows": 1107554, "sha256": COVID2020_SHA256},
        ],
        "data_quality": {"assessments": assessed_qc, "sales_filter_flow": filter_flow, "sales_source_year_date_year_mismatches": source_year_mismatches, "latest_filtered_sale_rows_by_year": sales_by_year},
        "design": {"target_years": [2019, 2020], "feature_information_cutoff": "fields from y-1 and earlier only", "full_eligible_population_ranked": True, "budgets": [5, 15, 25], "random_draws": args.draws, "seed": args.seed, "tie_break": "stable SHA-256 of seed/year/PIN; PIN not exported", "expected_error_model": "Ridge(alpha=1.0), median imputation and standardization fit only on y-1 sale-matched parcels outside held township; y-1 model trains the y test, so temporal and township holdout."},
        "limitations": ["Sale-price discrepancy is a proxy, not a confirmed assessment error or human-review benefit.", "Filtered transaction availability is selective; performance metrics condition on matched sales and coverage is reported.", "The assessed-values API snapshot was modified in 2026 and annual row counts differ from Phase 1; records are not the original historical snapshots.", "Earlier verified sales snapshot is not the requested Dec. 10, 2026 export.", "Reviewer assignment, review time, substantiation, conformal intervals, and independent ensemble predictions are unavailable.", "Model scores support proxy prioritization only; no operational queue is exported.", "2021-2026 stage analyses, Census ACS joins, and permit analysis are not included because complete validated inputs are unavailable."],
        "output_scope": "Aggregated research outputs only; no PIN-level results or parcel queue exported.",
    }
    (args.output_dir / "run_metadata.json").write_text(json.dumps(metadata, indent=2, default=str))
    print(json.dumps({"assessment_qc": assessed_qc, "sales_filter_flow": filter_flow, "sales_by_year": sales_by_year, "historical_join": hist_join.to_dict("records"), "allocation_rows": len(bench), "output_dir": str(args.output_dir)}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
