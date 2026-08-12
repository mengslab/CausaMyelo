from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge
from sklearn.metrics import r2_score, mean_absolute_error
from causamyelo.ingest.multimodal import load_multimodal_dataset
from causamyelo.validation.splits import donor_group_split
from causamyelo.dynamics.features import (
    build_temporal_pairs, baseline_feature_columns, dynamic_feature_columns, temporal_leakage_audit,
)


def _model(numeric: list[str], categorical: list[str], alpha: float = 5.0):
    pre = ColumnTransformer([
        ("num", StandardScaler(), numeric),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
    ])
    return Pipeline([("pre", pre), ("model", Ridge(alpha=alpha))])


def _fit_score(df, tr, te, target, numeric, categorical, alpha=5.0):
    X = df[numeric + categorical]
    y = df[target].astype(float)
    model = _model(numeric, categorical, alpha=alpha)
    model.fit(X.iloc[tr], y.iloc[tr])
    pred = model.predict(X.iloc[te])
    truth = y.iloc[te].to_numpy()
    return model, pred, {
        "r2": float(r2_score(truth, pred)),
        "mae": float(mean_absolute_error(truth, pred)),
        "n_test": int(len(te)),
    }


def evaluate(manifest_path: str | Path, report_path: str | Path | None = None, model_dir: str | Path | None = None, prediction_path: str | Path | None = None):
    tables = load_multimodal_dataset(manifest_path)
    pairs = build_temporal_pairs(tables["temporal_state"], tables["reporters"], tables["sample_summary"], horizon_h=6.0)
    pairs = pairs.dropna().reset_index(drop=True)
    tr, te = donor_group_split(pairs, test_fraction=0.28, seed=23)

    base_num, base_cat = baseline_feature_columns(pairs)
    dyn_num, dyn_cat = dynamic_feature_columns(pairs)
    audit = temporal_leakage_audit(pairs, tr, te, dyn_num + dyn_cat)

    targets = {
        "expansion": "target__expansion_log_growth",
        "differentiation": "target__differentiation_delta",
    }
    metrics = {}
    models = {}
    preds = pairs.iloc[te][["donor_id", "condition", "feature_time_h_actual", "target_time_h"]].copy()
    for label, target in targets.items():
        base_model, base_pred, base_m = _fit_score(pairs, tr, te, target, base_num, base_cat, alpha=5.0)
        dyn_model, dyn_pred, dyn_m = _fit_score(pairs, tr, te, target, dyn_num, dyn_cat, alpha=8.0)
        dyn_m["r2_gain_vs_static"] = float(dyn_m["r2"] - base_m["r2"])
        dyn_m["mae_improvement_vs_static"] = float(base_m["mae"] - dyn_m["mae"])
        # Also reconstruct the actual future endpoint for direct interpretability.
        if label == "expansion":
            current = pairs.iloc[te]["expansion_fold"].to_numpy()
            true_future = pairs.iloc[te]["target__expansion_fold"].to_numpy()
            static_future = current * np.exp(base_pred)
            dynamic_future = current * np.exp(dyn_pred)
        else:
            current = pairs.iloc[te]["differentiation_score"].to_numpy()
            true_future = pairs.iloc[te]["target__differentiation_score"].to_numpy()
            static_future = current + base_pred
            dynamic_future = current + dyn_pred
        endpoint_metrics = {
            "static": {"r2": float(r2_score(true_future, static_future)), "mae": float(mean_absolute_error(true_future, static_future))},
            "dynamic": {"r2": float(r2_score(true_future, dynamic_future)), "mae": float(mean_absolute_error(true_future, dynamic_future))},
        }
        metrics[label] = {"static_endpoint": base_m, "dynamic_clock": dyn_m, "reconstructed_future_endpoint": endpoint_metrics}
        models[f"{label}_static"] = base_model
        models[f"{label}_dynamic"] = dyn_model
        preds[f"current__{label}"] = current
        preds[f"true_change__{label}"] = pairs.iloc[te][target].to_numpy()
        preds[f"static_change__{label}"] = base_pred
        preds[f"dynamic_change__{label}"] = dyn_pred
        preds[f"true_future__{label}"] = true_future
        preds[f"static_future__{label}"] = static_future
        preds[f"dynamic_future__{label}"] = dynamic_future

    thresholds = {
        "minimum_dynamic_r2": 0.55,
        "minimum_r2_gain_vs_static": 0.05,
        "require_lower_mae": True,
    }
    per_target_pass = {}
    for label, m in metrics.items():
        d, b = m["dynamic_clock"], m["static_endpoint"]
        per_target_pass[label] = bool(
            d["r2"] >= thresholds["minimum_dynamic_r2"]
            and d["r2_gain_vs_static"] >= thresholds["minimum_r2_gain_vs_static"]
            and d["mae"] < b["mae"]
        )

    artifact_paths = {}
    if model_dir:
        md = Path(model_dir); md.mkdir(parents=True, exist_ok=True)
        for name, model in models.items():
            p = md / f"v020_{name}.joblib"
            joblib.dump(model, p)
            artifact_paths[name] = f"models/artifacts/{p.name}"

    if prediction_path:
        pp = Path(prediction_path); pp.parent.mkdir(parents=True, exist_ok=True)
        preds.to_csv(pp, index=False)

    train_donors = sorted(pairs.iloc[tr]["donor_id"].unique().tolist())
    test_donors = sorted(pairs.iloc[te]["donor_id"].unique().tolist())
    report = {
        "release": "0.2.0",
        "dataset_id": "causamyelo_demo_v0.2.0",
        "synthetic_demo": True,
        "prediction_task": "Use state/history available at time t to predict the next 6h change in GMP expansion/differentiation and reconstruct the t+6h future endpoint.",
        "split_provenance": {
            "group": "donor_id", "seed": 23, "test_fraction": 0.28,
            "train_donors": train_donors, "test_donors": test_donors,
        },
        "feature_contract": {
            "static_endpoint_features": base_num + base_cat,
            "dynamic_clock_feature_count": len(dyn_num + dyn_cat),
            "dynamic_clock_features": dyn_num + dyn_cat,
        },
        "metrics": metrics,
        "thresholds": thresholds,
        "per_target_pass": per_target_pass,
        "temporal_leakage_audit": audit,
        "model_artifacts": artifact_paths,
        "prediction_file": "reports/heldout_future_predictions.csv" if prediction_path else None,
        "exit_criterion_passed": bool(all(per_target_pass.values()) and audit["passed"]),
        "interpretation": "This release gate validates dynamic software behavior on a deterministic synthetic dataset only; it is not biological or therapeutic validation.",
    }
    if report_path:
        rp = Path(report_path); rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, indent=2))
    return report
