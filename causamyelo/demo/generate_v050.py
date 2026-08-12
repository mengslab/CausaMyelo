from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd
from causamyelo.generative import GenerativeComponent, GenerativeProgram, SyntheticGMPOracle, COMPONENT_LIBRARY, functional_fitness
from causamyelo.perturb import SignedCausalGraph

STATE_COLS=["mpo_activity","ros","redox_balance","xbp1s","perk","chop","atf6","nrf2","ampk","mtor","mitochondrial_state","lipid_stress","resilience_index","expansion_fold","differentiation_score","lineage_fidelity"]

def _comp(i,action,dose,start,duration,schedule="continuous",period=12,phase=0,width=3):
    return GenerativeComponent(f"R-{i}",action,float(dose),float(start),float(duration),schedule,float(period),float(width),float(phase))

def retrospective_programs(seed=59,n=72):
    rng=np.random.default_rng(seed); actions=list(COMPONENT_LIBRARY); out=[]
    anchors=[
      ("MPOi",),("XBP1a",),("AMPKa",),("PERKi",),("NRF2a",),("SCF",),("GMCSF",),
      ("MPOi","XBP1a"),("XBP1a","AMPKa"),("MPOi","NRF2a"),("SCF","XBP1a"),("SCF","AMPKa"),
      ("MPOi","XBP1a","SCF"),("PERKi","AMPKa","SCF"),("NRF2a","MTORi","SCF"),
      ("MPOi","XBP1a","AMPKa","SCF"),("MPOi","PERKi","AMPKa","IL3"),
      ("XBP1a","AMPKa","GMCSF"),("NRF2a","MTORi","IL3"),
    ]
    for j,acts in enumerate(anchors):
        cs=[]
        for k,a in enumerate(acts):
            d=COMPONENT_LIBRARY[a]["domain"]; start=24 if d=="cytokine" and a in {"GMCSF","IL3"} else 0
            sched="pulsed" if a in {"XBP1a","NRF2a","AMPKa"} else "continuous"
            cs.append(_comp(f"A{j}-{k}",a,.42+.04*((j+k)%4),start,48 if start else 60,sched,12,(j+k)%4*1.5,3))
        out.append(GenerativeProgram(f"RET-A{j:03d}",tuple(cs),"retrospective",0,None))
    while len(out)<n:
        ncomp=int(rng.integers(2,5)); chosen=list(rng.choice(actions,size=ncomp,replace=False)); cs=[]
        for k,a in enumerate(chosen):
            d=COMPONENT_LIBRARY[a]["domain"]
            if d=="cytokine": start=float(rng.choice([0,12,24,36])); dur=float(rng.choice([24,36,48])); sched=str(rng.choice(["continuous","pulsed"]))
            else: start=float(rng.choice([0,6,12,18])); dur=float(rng.choice([24,36,48,60])); sched=str(rng.choice(["continuous","pulsed","sinusoidal"]))
            cs.append(_comp(f"R{len(out)}-{k}",a,float(rng.uniform(.25,.70)),start,min(dur,72-start),sched,float(rng.choice([12,24])),float(rng.choice([0,1.5,3,6])),float(rng.choice([3,6]))))
        out.append(GenerativeProgram(f"RET-R{len(out):03d}",tuple(sorted(cs,key=lambda c:(c.start_h,c.action))),"retrospective",0,None))
    return out

def _baseline_rows(n_donors:int,seed:int):
    rng=np.random.default_rng(seed); rows=[]
    sources=["cord_blood","bone_marrow","mobilized_peripheral_blood"]
    for i in range(n_donors):
        phase=2*np.pi*i/max(1,n_donors); stress=.04*np.sin(1.7*i); mito=.60+.06*np.cos(.8*i); xbp=.54+.07*np.sin(.9*i)
        r={"donor_id":f"D{i:02d}","source_type":sources[i%3],"mpo_activity":np.clip(.48+.07*np.sin(.7*i)+stress,.2,.8),"ros":np.clip(.43+.06*np.sin(.6*i)+stress,.15,.8),
           "redox_balance":np.clip(.58-.04*np.sin(.6*i)-stress,.2,.85),"xbp1s":np.clip(xbp,.25,.85),"perk":np.clip(.38+.05*np.cos(.5*i)+stress,.15,.75),"chop":np.clip(.28+.04*np.sin(.55*i)+stress,.08,.65),
           "atf6":np.clip(.50+.05*np.cos(.45*i),.2,.8),"nrf2":np.clip(.52+.05*np.sin(.35*i),.2,.85),"ampk":np.clip(.52+.06*np.cos(.75*i),.2,.85),"mtor":np.clip(.46+.05*np.sin(.65*i),.15,.8),
           "mitochondrial_state":np.clip(mito,.25,.9),"lipid_stress":np.clip(.36+.05*np.sin(.4*i)+.5*stress,.1,.75),"resilience_index":np.clip(.61+.05*np.cos(.55*i)-.4*stress,.25,.9),
           "expansion_fold":1.0+float(rng.normal(0,.015)),"differentiation_score":np.clip(.22+.03*np.sin(.3*i),.1,.4),"lineage_fidelity":np.clip(.78+.035*np.cos(.5*i)-.2*stress,.55,.95)}
        rows.append(r)
    return pd.DataFrame(rows)

def generate_generative_benchmark(outdir:str|Path,seed:int=59,n_donors:int=24):
    outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True)
    baselines=_baseline_rows(n_donors,seed+2); donor_ids=baselines.donor_id.tolist(); rng=np.random.default_rng(seed); shuffled=np.array(donor_ids); rng.shuffle(shuffled)
    prospective=list(shuffled[-6:]); retrospective=list(shuffled[:-6])
    oracle=SyntheticGMPOracle(seed=53); programs=retrospective_programs(seed,n=72)
    rows=[]
    ctrl=GenerativeProgram("RET-CTRL",tuple(),"retrospective")
    for d in retrospective:
        b=baselines[baselines.donor_id==d].iloc[0].to_dict(); bstate={k:float(b[k]) for k in STATE_COLS}; di=donor_ids.index(d)
        cend=oracle.endpoint(bstate,ctrl,donor_index=di,step_h=6.0)
        for p in programs:
            e=oracle.endpoint(bstate,p,donor_index=di,step_h=6.0)
            rows.append({"donor_id":d,"program_id":p.program_id,"expansion_gain":float(e["expansion_fold"]/cend["expansion_fold"]-1),"lineage_fidelity_gain":float(e["lineage_fidelity"]-cend["lineage_fidelity"]),"functional_fitness_gain":float(e["downstream_functional_fitness"]-cend["downstream_functional_fitness"]),"control_expansion":cend["expansion_fold"],"control_lineage_fidelity":cend["lineage_fidelity"],"control_functional_fitness":cend["downstream_functional_fitness"]})
    pd.DataFrame(rows).to_csv(outdir/"retrospective_program_outcomes.csv",index=False)
    pd.DataFrame([{"program_id":p.program_id,"origin":p.origin,"components_json":json.dumps([c.to_dict() for c in p.components],sort_keys=True)} for p in programs]).to_csv(outdir/"retrospective_program_catalog.csv",index=False)
    baselines.to_csv(outdir/"generative_donor_baselines.csv",index=False)
    # Minimal longitudinal reporter layer retained for continuity with the v0.2/v0.3 clock object.
    reps=[]
    for _,b in baselines.iterrows():
        for t in range(0,73,6):
            reps.append({"donor_id":b.donor_id,"time_h":t,"MPO_redox_reporter":float(np.clip(b.redox_balance+.05*np.cos(2*np.pi*t/12),0,1)),"XBP1s_reporter":float(np.clip(b.xbp1s+.07*np.cos(2*np.pi*(t-3)/12),0,1)),"CHOP_reporter":float(np.clip(b.chop+.035*np.cos(2*np.pi*t/24),0,1)),"Mito_reporter":float(np.clip(b.mitochondrial_state+.05*np.cos(2*np.pi*(t-4)/24),0,1)),"LipidStress_reporter":float(np.clip(b.lipid_stress-.04*np.cos(2*np.pi*t/12),0,1))})
    pd.DataFrame(reps).to_csv(outdir/"reporters.csv",index=False)
    pd.DataFrame([{"axis":"XBP1s","period_h":12,"expected_demo_amplitude":.07},{"axis":"MPO_redox","period_h":12,"expected_demo_amplitude":.05},{"axis":"mitochondrial_state","period_h":24,"expected_demo_amplitude":.05}]).to_csv(outdir/"rhythm_decomposition_by_condition.csv",index=False)
    graph=SignedCausalGraph.default(); graph.save(outdir/"causal_graph.json"); graph.to_frame().to_csv(outdir/"causal_graph_edges.csv",index=False)
    manifest={"release":"0.5.0","parent_release":"0.4.0","dataset_id":"causamyelo_demo_v0.5.0","synthetic_demo":True,"generative_seed":seed,"retrospective_donors":retrospective,"prospective_donors":prospective,"retrospective_program_count":len(programs),"generative_domains":["upr","redox","metabolic","cytokine"],"prospective_outcomes_hidden_from_generator":True,"truth_boundary":"Prospective outcomes are generated by a deterministic synthetic oracle after candidate/model freeze. They are software-validation results, not biological efficacy, safety, or dosing evidence."}
    (outdir/"manifest.json").write_text(json.dumps(manifest,indent=2)); return manifest,programs
