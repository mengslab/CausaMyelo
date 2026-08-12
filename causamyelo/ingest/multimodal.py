from __future__ import annotations
from pathlib import Path
import json
import pandas as pd

REQUIRED_METADATA_BASE = ["cell_id", "donor_id", "sample_id", "experiment_id", "source_type", "state_label"]


def load_manifest(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def load_multimodal_dataset(manifest_path: str | Path) -> dict[str, pd.DataFrame]:
    manifest_path = Path(manifest_path)
    manifest = load_manifest(manifest_path)
    base = manifest_path.parent
    tables: dict[str, pd.DataFrame] = {}
    for key, rel in manifest["tables"].items():
        tables[key] = pd.read_csv(base / rel)

    missing = [c for c in REQUIRED_METADATA_BASE if c not in tables["metadata"].columns]
    if missing:
        raise ValueError(f"metadata is missing required columns: {missing}")
    if not ({"time_h", "time_day"} & set(tables["metadata"].columns)):
        raise ValueError("metadata requires one temporal column: time_h or time_day")
    if tables["metadata"]["cell_id"].duplicated().any():
        raise ValueError("metadata.cell_id must be unique")

    sample_level_tables = set(manifest.get("sample_level_tables", []))
    for name, df in tables.items():
        if name == "metadata" or name in sample_level_tables:
            continue
        if "cell_id" not in df.columns:
            raise ValueError(f"{name} requires cell_id")
        if df["cell_id"].duplicated().any():
            raise ValueError(f"{name}.cell_id must be unique")
    return tables


def join_modalities(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    out = tables["metadata"].copy()
    for name, df in tables.items():
        if name == "metadata" or "cell_id" not in df.columns:
            continue
        renamed = df.rename(columns={c: f"{name}__{c}" for c in df.columns if c != "cell_id"})
        out = out.merge(renamed, on="cell_id", how="left", validate="one_to_one")
    return out
