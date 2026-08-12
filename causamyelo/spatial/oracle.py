from __future__ import annotations
import hashlib
import numpy as np

SPATIAL_OUTCOMES=["gmp_infiltration","host_apc_activation","tumor_control","spatial_therapeutic_score"]

def _noise(seed_key:str, scale:float=0.004):
    h=int(hashlib.sha256(seed_key.encode()).hexdigest()[:12],16)%(2**32-1)
    return float(np.random.default_rng(h).normal(0,scale))

def _clip(x): return float(np.clip(x,0.0,1.0))

class SyntheticSpatialTumorOracle:
    """Auditable deterministic synthetic spatial-response oracle.

    The spatial terms are deliberately explicit so v0.9 tests whether a model that can see
    topology/gradients/migration/APC context predicts held-out tumor contexts better than an
    otherwise matched cell-intrinsic + bulk-composition baseline.
    """
    def evaluate(self, therapy:dict, context:dict, derived:dict) -> dict[str,float]:
        function=float(therapy["differentiated_function"]); routing=float(therapy["antigen_routing_score"]); resilience=float(therapy["resilience"]); lineage=float(therapy["lineage_fidelity"]); expansion=float(therapy["expansion"])
        infl=float(therapy["inflammatory_liability"]); off=float(therapy["off_target_liability"])
        access=float(derived["vascular_accessibility"]); chem=float(derived["chemokine_alignment"]); barrier=float(derived["stromal_barrier_effect"]); hyp=float(derived["hypoxic_penalty"]); apc=float(derived["host_apc_interaction_potential"]); heter=float(context["antigen_heterogeneity"]); coloc=float(context["antigen_apc_colocalization"])
        key=f"{therapy['therapy_id']}|{context['context_id']}"
        infiltration=_clip(.10+.18*resilience+.08*expansion+.30*access+.24*chem-.24*barrier-.17*hyp + _noise(key+'i'))
        apcact=_clip(.10+.22*routing+.28*apc+.20*coloc+.10*lineage-.08*infl + _noise(key+'a'))
        control=_clip(.08+.23*function+.16*routing+.18*access+.14*chem+.14*apc+.10*coloc-.16*barrier-.11*hyp-.06*off+.06*routing*heter + _noise(key+'c'))
        score=_clip(.10+.15*function+.12*routing+.11*resilience+.12*lineage+.16*access+.13*chem+.12*apc+.08*coloc-.11*barrier-.08*hyp-.06*infl-.05*off + _noise(key+'s',.003))
        return {"gmp_infiltration":infiltration,"host_apc_activation":apcact,"tumor_control":control,"spatial_therapeutic_score":score}
