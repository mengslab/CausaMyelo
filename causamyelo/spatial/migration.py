from __future__ import annotations
import numpy as np

def treatment_spatial_features(therapy:dict, context:dict)->dict[str,float]:
    resilience=float(therapy["resilience"]); routing=float(therapy["antigen_routing_score"]); function=float(therapy["differentiated_function"])
    vascular=float(context["tumor_vascular_contact"]); chem=float(context["chemokine_edge_alignment"]); barrier=float(context["stromal_barrier_index"]); hyp=float(context["hypoxic_fraction"]); apc=float(context["tumor_apc_contact"]); coloc=float(context["antigen_apc_colocalization"])
    return {
        "vascular_accessibility":float(np.clip(.25+.60*vascular+.15*resilience,0,1)),
        "chemokine_alignment":float(np.clip(.20+.50*chem+.18*function+.12*routing,0,1)),
        "stromal_barrier_effect":float(np.clip(.15+.72*barrier-.10*resilience,0,1)),
        "hypoxic_penalty":float(np.clip(.75*hyp-.18*resilience,0,1)),
        "host_apc_interaction_potential":float(np.clip(.18+.48*apc+.24*coloc+.18*routing,0,1)),
    }
