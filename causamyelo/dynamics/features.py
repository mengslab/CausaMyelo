from __future__ import annotations
import numpy as np
import pandas as pd

CLOCK_AXES = [
    "mpo_activity", "ros", "redox_balance", "ire1a", "xbp1s", "perk", "atf4", "chop", "atf6", "nrf2",
    "ampk", "mtor", "mito_potential", "ocr_reserve", "lipid_stress", "phospholipid_balance",
    "adaptive_upr", "terminal_upr", "mitochondrial_state", "clock_coherence", "resilience_index",
    "schedule_mpo_input", "schedule_xbp1_input",
]
REPORTERS = [
    "MPO_redox_reporter", "XBP1s_reporter", "CHOP_reporter", "ATF6_reporter", "NRF2_reporter",
    "AMPK_reporter", "mTOR_reporter", "Mito_reporter", "LipidStress_reporter",
]
OUTCOMES = ["expansion_fold", "differentiation_score", "lineage_fidelity", "colony_capacity"]


def build_temporal_pairs(
    temporal_state: pd.DataFrame,
    reporters: pd.DataFrame,
    sample_summary: pd.DataFrame,
    horizon_h: float = 6.0,
) -> pd.DataFrame:
    """Create strictly forward prediction pairs using only information available at feature_time_h."""
    keys = ["sample_id", "donor_id", "condition", "time_h"]
    x = temporal_state.merge(reporters, on=keys, how="inner", validate="one_to_one")
    x = x.merge(sample_summary, on=["sample_id", "donor_id", "condition", "time_h"], how="inner", validate="one_to_one", suffixes=("", "_summary"))
    if "source_type_summary" in x.columns:
        x["source_type"] = x["source_type"].fillna(x["source_type_summary"])
    x = x.sort_values(["donor_id", "condition", "time_h"]).reset_index(drop=True)

    # Causal-history features: previous observed value only, never a centered/future smoother.
    grp = x.groupby(["donor_id", "condition"], sort=False)
    lag_sources = CLOCK_AXES + REPORTERS + OUTCOMES
    for c in lag_sources:
        if c in x.columns:
            x[f"lag1__{c}"] = grp[c].shift(1)
            x[f"delta1__{c}"] = x[c] - x[f"lag1__{c}"]

    # Explicit clock basis available from clock time itself.
    for p in (12.0, 24.0):
        x[f"sin_{int(p)}h"] = np.sin(2 * np.pi * x["time_h"] / p)
        x[f"cos_{int(p)}h"] = np.cos(2 * np.pi * x["time_h"] / p)

    # Future targets are joined by donor/condition and exact future timestamp.
    future = x[["donor_id", "condition", "time_h"] + OUTCOMES].copy()
    future["feature_time_h"] = future["time_h"] - horizon_h
    future = future.drop(columns=["time_h"]).rename(columns={c: f"target__{c}" for c in OUTCOMES})
    out = x.merge(future, left_on=["donor_id", "condition", "time_h"], right_on=["donor_id", "condition", "feature_time_h"], how="inner", validate="one_to_one")
    out = out.rename(columns={"time_h": "feature_time_h_actual"}).drop(columns=["feature_time_h"])
    out["target_time_h"] = out["feature_time_h_actual"] + horizon_h
    out["horizon_h"] = horizon_h
    # Forward-change targets make the benchmark ask what happens next, rather than rewarding
    # persistence of the current endpoint level. They are derived strictly from the future target.
    out["target__expansion_log_growth"] = np.log(np.maximum(out["target__expansion_fold"], 1e-8) / np.maximum(out["expansion_fold"], 1e-8))
    out["target__differentiation_delta"] = out["target__differentiation_score"] - out["differentiation_score"]
    return out


def baseline_feature_columns(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    numeric = ["feature_time_h_actual", "expansion_fold", "differentiation_score", "lineage_fidelity", "colony_capacity"]
    categorical = ["source_type", "condition"]
    return [c for c in numeric if c in df.columns], [c for c in categorical if c in df.columns]


def dynamic_feature_columns(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    base_num, cats = baseline_feature_columns(df)
    current = [c for c in CLOCK_AXES + REPORTERS if c in df.columns]
    lag_delta = [c for c in df.columns if c.startswith("lag1__") or c.startswith("delta1__")]
    clocks = [c for c in ["sin_12h", "cos_12h", "sin_24h", "cos_24h"] if c in df.columns]
    # Do not permit target-prefixed fields in predictors.
    nums = [c for c in dict.fromkeys(base_num + current + lag_delta + clocks) if not c.startswith("target__")]
    return nums, cats


def temporal_leakage_audit(df: pd.DataFrame, train_idx, test_idx, dynamic_features: list[str]) -> dict:
    tr, te = df.iloc[train_idx], df.iloc[test_idx]
    donor_overlap = sorted(set(tr["donor_id"]) & set(te["donor_id"]))
    forward_only = bool((df["target_time_h"] > df["feature_time_h_actual"]).all())
    target_feature_leakage = sorted([c for c in dynamic_features if c.startswith("target__")])
    future_named_features = sorted([c for c in dynamic_features if "future" in c.lower()])
    return {
        "donor_overlap": donor_overlap,
        "forward_only": forward_only,
        "target_columns_excluded": len(target_feature_leakage) == 0,
        "future_named_features_excluded": len(future_named_features) == 0,
        "passed": len(donor_overlap) == 0 and forward_only and not target_feature_leakage and not future_named_features,
    }
