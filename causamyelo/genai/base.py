from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any
import hashlib, json, os, shlex


def sha256_file(path: str | Path) -> str:
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()


def jsonable(x):
    if hasattr(x,'model_dump'): return x.model_dump()
    if hasattr(x,'__dataclass_fields__'): return asdict(x)
    if isinstance(x,Path): return str(x)
    return x

@dataclass
class BackendReadiness:
    model_id: str
    adapter_ready: bool
    source_ready: bool=False
    checkpoint_ready: bool=False
    environment_ready: bool=False
    execution_profiles: list[str]=field(default_factory=list)
    status: str='NOT_CONFIGURED'
    source_path: str|None=None
    checkpoint_paths: list[str]=field(default_factory=list)
    missing: list[str]=field(default_factory=list)
    details: dict[str,Any]=field(default_factory=dict)

@dataclass
class GenAIRequest:
    model_id: str
    project_id: str='gse150344-reference'
    task: str='design'
    input_path: str|None=None
    execution_profile: str='auto'
    parameters: dict[str,Any]=field(default_factory=dict)
    candidate_id: str|None=None

@dataclass
class CommandPlan:
    model_id: str
    profile: str
    cwd: str
    argv: list[str]
    env: dict[str,str]=field(default_factory=dict)
    output_dir: str|None=None
    expected_outputs: list[str]=field(default_factory=list)
    notes: list[str]=field(default_factory=list)

    @property
    def display(self): return ' '.join(shlex.quote(str(x)) for x in self.argv)

@dataclass
class GenAIArtifact:
    artifact_id: str
    role: str
    path: str
    media_type: str|None=None
    sha256: str|None=None
    metadata: dict[str,Any]=field(default_factory=dict)

@dataclass
class GenAIResult:
    run_id: str
    model_id: str
    task: str
    status: str
    artifacts: list[GenAIArtifact]=field(default_factory=list)
    metrics: dict[str,Any]=field(default_factory=dict)
    candidate_ref: str|None=None
    evidence_ids: list[str]=field(default_factory=list)
    upstream_command: str|None=None
    execution_profile: str|None=None
    truthfulness: str='Model outputs are computational predictions/designs and are not biological validation.'

class GenAIAdapter(ABC):
    model_id: str
    family: str='Baker/IPD'
    task_label: str=''

    def __init__(self, root: str|Path, environment_manager):
        self.root=Path(root).resolve(); self.envm=environment_manager

    @abstractmethod
    def readiness(self) -> BackendReadiness: ...
    @abstractmethod
    def plan(self, request: GenAIRequest, run_dir: Path) -> CommandPlan: ...
    @abstractmethod
    def parse_outputs(self, request: GenAIRequest, run_id: str, run_dir: Path, plan: CommandPlan) -> GenAIResult: ...

    def descriptor(self):
        r=self.readiness()
        return {
            'model_id':self.model_id,'family':self.family,'task':self.task_label,
            'status':r.status,'adapter_ready':r.adapter_ready,'source_ready':r.source_ready,
            'checkpoint_ready':r.checkpoint_ready,'environment_ready':r.environment_ready,
            'execution_profiles':r.execution_profiles,'source_path':r.source_path,
            'checkpoint_paths':r.checkpoint_paths,'missing':r.missing,'details':r.details,
        }
