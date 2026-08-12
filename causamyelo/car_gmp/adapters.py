from __future__ import annotations
from dataclasses import dataclass
from .spec import BINDERS

@dataclass
class BinderAdapterResult:
    binder_id: str
    embedding: list[float]
    source: str
    bundled: bool

class LocalBinderFeatureAdapter:
    name="local-binder-feature-adapter"
    bundled=True
    def encode(self,binder_id:str)->BinderAdapterResult:
        b=BINDERS[binder_id]
        emb=[float(b[k]) for k in ["affinity","specificity","stability","developability"]]
        return BinderAdapterResult(binder_id,emb,self.name,True)

class ExternalProteinAdapterContract:
    """Interface contract only. External protein foundation/design models are not bundled."""
    def __init__(self,name:str): self.name=name; self.bundled=False
    def available(self)->bool: return False
    def encode(self,*args,**kwargs):
        raise RuntimeError(f"{self.name} is an external adapter contract and is not bundled in CausaMyelo v0.6.0")

EXTERNAL_ADAPTERS={
    "protein_language_model":ExternalProteinAdapterContract("protein-language-model"),
    "binder_generator":ExternalProteinAdapterContract("binder-generator"),
    "structure_backend":ExternalProteinAdapterContract("structure-backend"),
}
