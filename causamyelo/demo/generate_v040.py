from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd
from causamyelo.demo.generate_v030 import generate_demo as generate_v030
from causamyelo.perturb import SignedCausalGraph, PerturbationComponent, PerturbationProgram, GEARSStyleAdapter, TxPertStyleAdapter

STATE_COLS=["mpo_activity","ros","redox_balance","xbp1s","perk","chop","atf6","nrf2","ampk","mtor","mitochondrial_state","lipid_stress","resilience_index","expansion_fold","differentiation_score","lineage_fidelity"]
GRAPH_TO_STATE={
    "MPO":"mpo_activity","ROS":"ros","REDOX":"redox_balance","XBP1":"xbp1s","PERK":"perk","CHOP":"chop","ATF6":"atf6","NRF2":"nrf2","AMPK":"ampk","MTOR":"mtor","MITO":"mitochondrial_state","LIPID":"lipid_stress","RESILIENCE":"resilience_index","EXPANSION":"expansion_fold","DIFFERENTIATION":"differentiation_score"
}

def _c(cid,mod,target,direction,dose,start=0,duration=72,schedule="continuous",period=12,width=3,phase=0):
    return PerturbationComponent(cid,mod,target,direction,dose,start,duration,schedule,period,width,phase)

def programs()->list[PerturbationProgram]:
    # Training interventions span target, modality, dose and timing space. Held-out programs test
    # unseen single interventions and unseen combinations without introducing an unseen biology node.
    return [
      PerturbationProgram("CTRL",tuple(),False,"No perturbation"),
      PerturbationProgram("CRISPRi_MPO",(_c("c1","crispri","MPO",-1,.55),),False,"MPO CRISPRi"),
      PerturbationProgram("CRISPRa_XBP1",(_c("c2","crispra","XBP1",+1,.50,schedule="pulsed",phase=3),),False,"pulsed XBP1 CRISPRa"),
      PerturbationProgram("CRISPRi_PERK",(_c("c3","crispri","PERK",-1,.48),),False,"PERK CRISPRi"),
      PerturbationProgram("CRISPRa_NRF2",(_c("c4","crispra","NRF2",+1,.46,schedule="pulsed",phase=0),),False,"NRF2 CRISPRa"),
      PerturbationProgram("CRISPRa_ATF6",(_c("c5","crispra","ATF6",+1,.44),),False,"ATF6 CRISPRa"),
      PerturbationProgram("Drug_MPOi_low",(_c("c6","pharmacology","MPO",-1,.36),),False,"low-dose MPO inhibitor"),
      PerturbationProgram("Drug_MPOi_high",(_c("c7","pharmacology","MPO",-1,.70),),False,"high-dose MPO inhibitor"),
      PerturbationProgram("Drug_AMPKa",(_c("c8","pharmacology","AMPK",+1,.52,schedule="pulsed",phase=0),),False,"pulsed AMPK activator"),
      PerturbationProgram("Drug_MTORi",(_c("c9","pharmacology","MTOR",-1,.50),),False,"mTOR inhibitor"),
      PerturbationProgram("Drug_PERKi",(_c("c10","pharmacology","PERK",-1,.38,start=9),),False,"delayed PERK inhibitor"),
      PerturbationProgram("Combo_MPOi_XBP1a",(_c("c11a","pharmacology","MPO",-1,.44),_c("c11b","crispra","XBP1",+1,.42,schedule="pulsed",phase=3)),False,"MPO inhibition + XBP1 activation"),
      PerturbationProgram("Combo_PERKi_NRF2a",(_c("c12a","crispri","PERK",-1,.40),_c("c12b","crispra","NRF2",+1,.38,schedule="pulsed",phase=0)),False,"PERK inhibition + NRF2 activation"),
      PerturbationProgram("Combo_AMPKa_MTORi",(_c("c13a","pharmacology","AMPK",+1,.42,schedule="pulsed"),_c("c13b","pharmacology","MTOR",-1,.42)),False,"AMPK activation + mTOR inhibition"),
      # Held-out programs
      PerturbationProgram("U_SINGLE_CRISPRi_MPO_delayed",(_c("u1","crispri","MPO",-1,.72,start=12),),True,"unseen delayed/high-dose single CRISPRi"),
      PerturbationProgram("U_SINGLE_Drug_XBP1a_pulsed",(_c("u2","pharmacology","XBP1",+1,.58,start=6,schedule="pulsed",phase=1.5),),True,"unseen modality/dose/timing single"),
      PerturbationProgram("U_COMBO_PERKi_AMPKa",(_c("u3a","crispri","PERK",-1,.43),_c("u3b","pharmacology","AMPK",+1,.48,schedule="pulsed",phase=1.5)),True,"unseen genetic+drug combination"),
      PerturbationProgram("U_COMBO_NRF2a_MTORi_delayed",(_c("u4a","crispra","NRF2",+1,.42,schedule="pulsed"),_c("u4b","pharmacology","MTOR",-1,.46,start=12)),True,"unseen combination and delayed timing"),
    ]

def _clip_state(name,val):
    if name=="expansion_fold": return float(max(.5,val))
    return float(np.clip(val,.01,.99))

def _initial_state(control:pd.DataFrame, donor:str, rng)->dict[str,float]:
    g=control[control.donor_id==donor].sort_values("time_h").iloc[0]
    # baseline-derived initial state; outcome fields are linked from sample summary before this function.
    return {c:float(g[c])+float(rng.normal(0,.006 if c!="expansion_fold" else .01)) for c in STATE_COLS}

def _circadian_baseline(state:dict,t:float, donor_phase:float)->dict[str,float]:
    c12=np.cos(2*np.pi*(t-donor_phase)/12); c24=np.cos(2*np.pi*(t-donor_phase*.5)/24)
    target=dict(state)
    # small endogenous drift so timing is relevant even without treatment.
    target["redox_balance"] += .018*c12; target["xbp1s"] += .025*c12
    target["mitochondrial_state"] += .020*c24; target["lipid_stress"] -= .015*c12
    target["resilience_index"] += .018*c12+.012*c24
    return target

def generate_perturbation_benchmark(outdir:str|Path,seed:int=41,n_donors:int=22):
    outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True)
    # Preserve the complete v0.3 longitudinal/multimodal demo as the state foundation.
    manifest_v030=generate_v030(outdir,seed=31,n_donors=n_donors,cells_per_sample=3)
    temporal=pd.read_csv(outdir/"temporal_state.csv")
    summary=pd.read_csv(outdir/"sample_summary.csv")
    control=temporal[temporal.condition=="control"].merge(summary[["sample_id","expansion_fold","differentiation_score","lineage_fidelity"]],on="sample_id",how="left",suffixes=("","_summary"))
    for c in ["expansion_fold","differentiation_score","lineage_fidelity"]:
        if f"{c}_summary" in control: control[c]=control[f"{c}_summary"]
    donors=sorted(control.donor_id.unique())
    rng=np.random.default_rng(seed); graph=SignedCausalGraph.default(); gears=GEARSStyleAdapter(graph); tx=TxPertStyleAdapter(graph)
    progs=programs(); prog_map={p.intervention_id:p for p in progs}
    graph.save(outdir/"causal_graph.json"); graph.to_frame().to_csv(outdir/"causal_graph_edges.csv",index=False)
    catalog=[]; components=[]
    for p in progs:
        catalog.append({"intervention_id":p.intervention_id,"held_out":p.held_out,"n_components":len(p.components),"description":p.description})
        for c in p.components: components.append({"intervention_id":p.intervention_id,"held_out":p.held_out,**c.to_dict()})
    pd.DataFrame(catalog).to_csv(outdir/"perturbation_catalog.csv",index=False); pd.DataFrame(components).to_csv(outdir/"perturbation_components.csv",index=False)

    rows=[]; feature_rows=[]
    for di,donor in enumerate(donors):
        donor_phase=float((di*1.37)%6-3); donor_gain=1.0+0.12*np.sin(di*1.9); donor_stress=.04*np.cos(di*.83)
        # baseline donor context, later compressed into latent variables by validation.
        base0=_initial_state(control,donor,rng)
        base0["resilience_index"]=_clip_state("resilience_index",base0["resilience_index"]+donor_stress)
        for p in progs:
            # Irregular observation grid identical in expectation, different by donor/intervention.
            times=[0.0]
            while times[-1]<72:
                step=float(rng.choice([3.0,4.5,6.0,7.5],p=[.22,.28,.34,.16])); nxt=min(72.0,times[-1]+step)
                if nxt==times[-1]: break
                times.append(nxt)
            state=base0.copy(); cum_direct={n:0.0 for n in graph.nodes}
            for i,t in enumerate(times):
                direct=p.direct_stimulus(t); gemb=graph.propagate(direct)
                txemb=tx.encode(p,t); gearsemb=gears.encode(p,t)
                row={"donor_id":donor,"intervention_id":p.intervention_id,"held_out":p.held_out,"time_h":t,"source_type":["cord_blood","bone_marrow","mobilized_peripheral_blood"][di%3]}
                row.update(state); row.update({f"direct__{n}":float(direct.get(n,0.0)) for n in graph.nodes}); row.update(gearsemb); row.update(txemb)
                rows.append(row)
                if i==len(times)-1: continue
                t1=times[i+1]; dt=t1-t; mid=(t+t1)/2
                direct_mid=p.direct_stimulus(mid); prop=graph.propagate(direct_mid)
                # truth dynamics: relaxation + signed causal effect + donor/time response + mild nonlinear combination synergy.
                target=_circadian_baseline(state,mid,donor_phase)
                new=dict(state)
                combo=max(0,len(p.components)-1)
                synergy=.035*combo*np.tanh(sum(abs(v) for v in direct_mid.values()))
                for node,col in GRAPH_TO_STATE.items():
                    effect=prop.get(node,0.0)
                    if col=="expansion_fold":
                        growth=.012 + donor_gain*(.032*prop.get("EXPANSION",0)+.022*prop.get("RESILIENCE",0)-.012*prop.get("CHOP",0)) + .008*np.cos(2*np.pi*mid/24)+synergy
                        new[col]=_clip_state(col,state[col]*np.exp(np.clip(growth*dt,-.25,.35))+rng.normal(0,.006))
                    elif col=="differentiation_score":
                        rate=.010 + .045*prop.get("DIFFERENTIATION",0)-.020*prop.get("RESILIENCE",0)+.010*np.sin(2*np.pi*mid/24)-.4*synergy
                        new[col]=_clip_state(col,state[col]+rate*dt+rng.normal(0,.006))
                    else:
                        relax=.10*(target[col]-state[col])
                        response=donor_gain*.105*effect
                        # amplify direct target control and preserve sign in synthetic truth.
                        direct_node=direct_mid.get(node,0.0)
                        response += .085*direct_node
                        if col=="resilience_index": response += synergy
                        new[col]=_clip_state(col,state[col]+dt*(relax+response)/4.5+rng.normal(0,.0055))
                # derived mechanistic coupling not entirely captured by a single graph path.
                new["ros"]=_clip_state("ros",new["ros"]+.07*(new["mpo_activity"]-state["mpo_activity"]))
                new["redox_balance"]=_clip_state("redox_balance",new["redox_balance"]-.055*(new["ros"]-state["ros"]))
                new["chop"]=_clip_state("chop",new["chop"]+.05*(new["perk"]-state["perk"]))
                new["resilience_index"]=_clip_state("resilience_index",new["resilience_index"]+.035*(new["xbp1s"]-state["xbp1s"])+.03*(new["mitochondrial_state"]-state["mitochondrial_state"])-.025*(new["lipid_stress"]-state["lipid_stress"])-.03*(new["chop"]-state["chop"]))
                new["lineage_fidelity"]=_clip_state("lineage_fidelity",state["lineage_fidelity"]+dt*(.012*(new["resilience_index"]-.5)-.010*(new["differentiation_score"]-.3))/4.5+rng.normal(0,.004))
                state=new
    traj=pd.DataFrame(rows).sort_values(["donor_id","intervention_id","time_h"]).reset_index(drop=True)
    traj.to_csv(outdir/"perturbation_trajectories.csv",index=False)

    manifest={
      **manifest_v030,"release":"0.4.0","dataset_id":"causamyelo_demo_v0.4.0","perturbation_seed":seed,
      "perturbation_programs":[p.intervention_id for p in progs],
      "heldout_interventions":[p.intervention_id for p in progs if p.held_out],
      "known_interventions":[p.intervention_id for p in progs if not p.held_out],
      "perturbation_modalities":["crispri","crispra","pharmacology"],
      "causal_graph":"causal_graph.json","perturbation_trajectories":"perturbation_trajectories.csv",
      "truth_boundary":"All perturbation outcomes are deterministic synthetic software-benchmark values, not biological or therapeutic evidence."
    }
    (outdir/"manifest.json").write_text(json.dumps(manifest,indent=2))
    return manifest

if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument("outdir"); args=ap.parse_args(); print(json.dumps(generate_perturbation_benchmark(args.outdir),indent=2))
