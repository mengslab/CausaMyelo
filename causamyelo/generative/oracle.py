from __future__ import annotations
import numpy as np
from causamyelo.perturb.graph import SignedCausalGraph
from .spec import GenerativeProgram

STATE_COLS=["mpo_activity","ros","redox_balance","xbp1s","perk","chop","atf6","nrf2","ampk","mtor","mitochondrial_state","lipid_stress","resilience_index","expansion_fold","differentiation_score","lineage_fidelity"]
GRAPH_TO_STATE={"MPO":"mpo_activity","ROS":"ros","REDOX":"redox_balance","XBP1":"xbp1s","PERK":"perk","CHOP":"chop","ATF6":"atf6","NRF2":"nrf2","AMPK":"ampk","MTOR":"mtor","MITO":"mitochondrial_state","LIPID":"lipid_stress","RESILIENCE":"resilience_index","EXPANSION":"expansion_fold","DIFFERENTIATION":"differentiation_score"}

def _clip(k,v): return float(max(.5,v)) if k=="expansion_fold" else float(np.clip(v,.01,.99))

def functional_fitness(state:dict[str,float], late_gmcsf:float=0.0, late_il3:float=0.0)->float:
    """Synthetic downstream fitness index for software validation only."""
    val=(.22*state["lineage_fidelity"]+.18*state["resilience_index"]+.16*state["mitochondrial_state"]+
         .10*state["redox_balance"]+.10*state["xbp1s"]+.07*state["nrf2"]+.08*(1-state["chop"])+
         .05*(1-state["lipid_stress"])+.025*late_gmcsf+.015*late_il3)
    return float(np.clip(val,.01,.99))

class SyntheticGMPOracle:
    """Hidden deterministic synthetic outcome generator used only after design freeze.

    It is intentionally separate from the surrogate/generator. Its equations are a software
    benchmark, not a biological model or treatment recommendation.
    """
    def __init__(self,seed:int=53): self.seed=seed; self.graph=SignedCausalGraph.default()
    def _graph_direct(self,program:GenerativeProgram,t:float):
        direct={}; cyto={"SCF":0.0,"IL3":0.0,"GMCSF":0.0}
        for c in program.components:
            a=c.activity_at(t); m=c.meta
            if m["domain"]=="cytokine": cyto[c.action]+=max(0.0,a)
            else: direct[m["target"]]=direct.get(m["target"],0.0)+a
        return direct,cyto
    def rollout(self,baseline:dict[str,float],program:GenerativeProgram,donor_index:int=0,horizon_h:float=72.0,step_h:float=3.0)->list[dict]:
        # Noise is candidate/donor deterministic, so reruns are reproducible while the generator cannot access it.
        stable=sum((i+1)*ord(ch) for i,ch in enumerate(program.program_id))%100000
        rng=np.random.default_rng(self.seed+1009*donor_index+stable)
        state={k:float(baseline[k]) for k in STATE_COLS}; donor_gain=1+.10*np.sin(1.17*donor_index+.3)
        rows=[]; late_gm=0.; late_il3=0.
        for t in np.arange(0,horizon_h+1e-9,step_h):
            _,cy=self._graph_direct(program,float(t)); late_gm=max(late_gm,cy["GMCSF"] if t>=24 else 0.); late_il3=max(late_il3,cy["IL3"] if t>=24 else 0.)
            rows.append({"time_h":float(t),**state,"downstream_functional_fitness":functional_fitness(state,late_gm,late_il3)})
            if t>=horizon_h: break
            mid=t+step_h/2; direct,cy=self._graph_direct(program,float(mid)); prop=self.graph.propagate(direct)
            # Cytokines are abstract bounded inputs: SCF favors early expansion/retention; IL3/GM-CSF favor later competence.
            scf=cy["SCF"]; il3=cy["IL3"]; gm=cy["GMCSF"]
            early=float(mid<=36); late=float(mid>=24)
            synergy=.020*np.tanh(abs(prop.get("XBP1",0))+abs(prop.get("MPO",0))+abs(prop.get("AMPK",0)))
            new=dict(state)
            for node,col in GRAPH_TO_STATE.items():
                eff=prop.get(node,0.0)
                if col=="expansion_fold":
                    growth=.010+donor_gain*(.030*prop.get("EXPANSION",0)+.024*prop.get("RESILIENCE",0)-.012*prop.get("CHOP",0))
                    growth += early*(.024*scf+.010*il3)+.006*np.cos(2*np.pi*mid/24)+synergy
                    new[col]=_clip(col,state[col]*np.exp(np.clip(growth*step_h,-.22,.32))+rng.normal(0,.004))
                elif col=="differentiation_score":
                    rate=.008+.040*prop.get("DIFFERENTIATION",0)-.018*prop.get("RESILIENCE",0)+late*(.014*gm+.008*il3)-early*.010*scf
                    new[col]=_clip(col,state[col]+rate*step_h+rng.normal(0,.004))
                else:
                    rhythm=.010*np.cos(2*np.pi*mid/(12 if col in {"xbp1s","redox_balance","lipid_stress"} else 24))
                    response=donor_gain*.085*eff+.070*direct.get(node,0.0)+rhythm
                    if col=="resilience_index": response+=.018*scf*early+.012*il3+.010*synergy
                    new[col]=_clip(col,state[col]+step_h*response/4.5+rng.normal(0,.0035))
            new["ros"]=_clip("ros",new["ros"]+.06*(new["mpo_activity"]-state["mpo_activity"]))
            new["redox_balance"]=_clip("redox_balance",new["redox_balance"]-.05*(new["ros"]-state["ros"]))
            new["chop"]=_clip("chop",new["chop"]+.045*(new["perk"]-state["perk"]))
            new["resilience_index"]=_clip("resilience_index",new["resilience_index"]+.035*(new["xbp1s"]-state["xbp1s"])+.028*(new["mitochondrial_state"]-state["mitochondrial_state"])-.025*(new["lipid_stress"]-state["lipid_stress"])-.03*(new["chop"]-state["chop"]))
            # Fidelity benefits from resilient early expansion but is penalized by excessive continuous cytokine pressure.
            cyburden=scf+il3+gm
            fidelity_rate=.010*(new["resilience_index"]-.45)-.008*max(0,new["differentiation_score"]-.45)-.006*max(0,cyburden-.8)
            new["lineage_fidelity"]=_clip("lineage_fidelity",state["lineage_fidelity"]+step_h*fidelity_rate/4.5+rng.normal(0,.0028))
            state=new
        return rows
    def endpoint(self,baseline,program,donor_index=0,**kwargs): return self.rollout(baseline,program,donor_index,**kwargs)[-1]
