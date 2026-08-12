from __future__ import annotations
from typing import Literal
from pydantic import Field
from .base import CMBaseModel

class EvidenceRecord(CMBaseModel):
    evidence_id: str
    candidate_id: str | None = None
    claim: str
    evidence_type: Literal["source", "prediction", "experiment", "replication", "negative_result", "failure", "audit"]
    model_id: str | None = None
    model_version: str | None = None
    dataset_ids: list[str] = Field(default_factory=list)
    prediction: dict | None = None
    uncertainty: dict | None = None
    experiment_id: str | None = None
    observed_result: dict | None = None
    preregistered: bool = False
    status: Literal["proposed", "supported", "not_supported", "failed", "replicated"] = "proposed"
    notes: str | None = None
