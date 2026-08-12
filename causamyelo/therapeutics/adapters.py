from __future__ import annotations
import hashlib
import numpy as np
from .spec import SMALL_MOLECULE_SCAFFOLDS, PROTEIN_FORMATS, REGULATORY_ARCHITECTURES, TherapeuticComponent

def _stable_jitter(text:str, scale=.02)->float:
    u=int(hashlib.sha256(text.encode()).hexdigest()[:12],16)/float(16**12)
    return (u-.5)*2*scale

class LocalSmallMoleculeGenAIAdapter:
    """Offline abstract small-molecule design adapter. No chemical structure is generated."""
    name="local-abstract-small-molecule-generator"
    biological_molecular_prediction=False
    def profile(self,c:TherapeuticComponent)->dict:
        x=SMALL_MOLECULE_SCAFFOLDS[c.variant_id]; j=_stable_jitter(f"sm|{c.variant_id}|{c.target_axis}")
        potency=float(np.clip(x["property"]+.05*(c.strength-.7)+j,0,1))
        return {"docking_property_proxy":potency,"synthesizability":x["synth"],"selectivity_proxy":x["selectivity"],"liability_proxy":x["liability"],"biological_molecular_prediction":False}

class LocalProteinGenAIAdapter:
    """Offline abstract protein/peptide design adapter. No amino-acid sequence is generated."""
    name="local-abstract-protein-generator"
    biological_structure_prediction=False
    def profile(self,c:TherapeuticComponent)->dict:
        x=PROTEIN_FORMATS[c.variant_id]; j=_stable_jitter(f"prot|{c.variant_id}|{c.target_axis}")
        return {"interface_proxy":float(np.clip(x["interface"]+.04*(c.strength-.7)+j,0,1)),"stability_proxy":x["stability"],"manufacturability":x["manufacturability"],"expression_burden":x["burden"],"biological_structure_prediction":False}

class LocalRegulatoryGenAIAdapter:
    """Offline abstract regulatory-element design adapter. No nucleotide sequence is generated."""
    name="local-abstract-regulatory-generator"
    biological_sequence_prediction=False
    def profile(self,c:TherapeuticComponent)->dict:
        x=REGULATORY_ARCHITECTURES[c.variant_id]; j=_stable_jitter(f"reg|{c.variant_id}|{c.target_axis}")
        return {"specificity_proxy":float(np.clip(x["specificity"]+j,0,1)),"manufacturability":x["manufacturability"],"expression_burden":x["expression_burden"],"temporal_control":x["temporal_control"],"biological_sequence_prediction":False}

EXTERNAL_ADAPTER_CONTRACTS = {
    "small_molecule_genai": {"interface":"SmallMoleculeGeneratorAdapter","bundled":False,"examples":["REINVENT-style backend","diffusion/generative chemistry backend"],"truth_boundary":"No external molecular generator is bundled or executed in v0.8.0."},
    "protein_genai": {"interface":"ProteinGeneratorAdapter","bundled":False,"examples":["protein language-model backend","diffusion/sequence-design backend"],"truth_boundary":"No external protein foundation/generative model is bundled or executed in v0.8.0."},
    "regulatory_genai": {"interface":"RegulatoryElementGeneratorAdapter","bundled":False,"examples":["regulatory sequence design backend"],"truth_boundary":"No real regulatory DNA sequence generator is bundled or executed in v0.8.0."},
}
