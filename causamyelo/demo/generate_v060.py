from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd
from causamyelo.car_gmp import CARArchitecture, PREDEFINED_BASELINES, BINDERS, HINGES, TMS, SIGNALS, PROMOTERS, SyntheticCARGMPOracle


def _clock_from_components(program:dict)->dict:
    # Abstract translation of the frozen v0.5 synthetic program into state coordinates.
    state={"resilience":.61,"adaptive_upr":.54,"terminal_upr":.30,"mitochondrial_reserve":.60,"lipid_stress":.35,"clock_coherence":.58}
    for c in program.get("components",[]):
        a=c["action"]; dose=float(c["dose"]); start=float(c["start_h"]); dur=float(c["duration_h"]); sched=c["schedule_type"]
        coverage=max(0.15,min(1.0,dur/72.0)); timing=1.0-.12*min(start,36)/36.0; pulse={"continuous":.90,"pulsed":1.00,"sinusoidal":.96}.get(sched,.9); w=dose*coverage*timing*pulse
        if a=="XBP1a": state["adaptive_upr"]+=.18*w; state["resilience"]+=.10*w; state["clock_coherence"]+=.08*w
        elif a=="PERKi": state["terminal_upr"]-=.16*w; state["resilience"]+=.08*w
        elif a=="ATF6a": state["adaptive_upr"]+=.10*w; state["resilience"]+=.06*w
        elif a=="MPOi": state["lipid_stress"]-=.05*w; state["resilience"]+=.10*w; state["clock_coherence"]+=.03*w
        elif a=="NRF2a": state["resilience"]+=.12*w; state["terminal_upr"]-=.05*w
        elif a=="AMPKa": state["mitochondrial_reserve"]+=.15*w; state["resilience"]+=.07*w
        elif a=="MTORi": state["lipid_stress"]-=.08*w; state["resilience"]+=.04*w
        elif a in {"SCF","IL3","GMCSF"}: state["clock_coherence"]+=.025*w
    for k in state: state[k]=float(np.clip(state[k],.05,.95))
    return state


def build_clock_profiles(parent_frozen_path:Path):
    baseline={"program_id":"CLOCK-BASELINE","source":"v0.5.0-baseline","resilience":.61,"adaptive_upr":.54,"terminal_upr":.30,"mitochondrial_reserve":.60,"lipid_stress":.35,"clock_coherence":.58}
    profiles={baseline["program_id"]:baseline}
    if parent_frozen_path.exists():
        d=json.loads(parent_frozen_path.read_text())
        for i,item in enumerate(d.get("selected_programs",[])[:6]):
            p=item["program"]; s=_clock_from_components(p); pid=f"CLOCK-{p['program_id']}"; profiles[pid]={"program_id":pid,"source_program_id":p["program_id"],"source":"v0.5.0-frozen-generated",**s}
    # Ensure enough profiles even if the parent artifact is absent.
    if len(profiles)<4:
        profiles.update({
            "CLOCK-BALANCED":{"program_id":"CLOCK-BALANCED","source":"fallback-synthetic","resilience":.72,"adaptive_upr":.66,"terminal_upr":.23,"mitochondrial_reserve":.70,"lipid_stress":.28,"clock_coherence":.68},
            "CLOCK-MITO":{"program_id":"CLOCK-MITO","source":"fallback-synthetic","resilience":.68,"adaptive_upr":.59,"terminal_upr":.27,"mitochondrial_reserve":.78,"lipid_stress":.29,"clock_coherence":.64},
            "CLOCK-UPR":{"program_id":"CLOCK-UPR","source":"fallback-synthetic","resilience":.70,"adaptive_upr":.72,"terminal_upr":.22,"mitochondrial_reserve":.66,"lipid_stress":.31,"clock_coherence":.71},
        })
    return profiles


def donor_table(n=24,seed=101):
    rng=np.random.default_rng(seed); rows=[]; sources=["cord_blood","bone_marrow","mobilized_peripheral_blood"]
    for i in range(n):
        stress=float(np.clip(.28+.12*np.sin(.67*i)+rng.normal(0,.02),.08,.58)); res=float(np.clip(.60+.08*np.cos(.51*i)-.10*stress,.38,.82)); mito=float(np.clip(.62+.08*np.sin(.43*i)-.06*stress,.40,.86))
        rows.append({"donor_id":f"D{i:02d}","source_type":sources[i%3],"baseline_resilience":res,"baseline_mito":mito,"stress_liability":stress})
    return pd.DataFrame(rows)


def retrospective_cars(clock_ids,seed=103,n=96):
    rng=np.random.default_rng(seed); out=[]
    # Anchors provide complete component coverage and include all predefined baselines.
    out.extend([CARArchitecture(f"RET-{b.car_id}",b.binder,b.hinge,b.transmembrane,b.signaling,b.promoter,b.expression_scale,b.metabolic_program_id,"retrospective") for b in PREDEFINED_BASELINES])
    i=len(out)
    while len(out)<n:
        out.append(CARArchitecture(f"RET-CAR-{i:03d}",str(rng.choice(list(BINDERS))),str(rng.choice(list(HINGES))),str(rng.choice(list(TMS))),str(rng.choice(list(SIGNALS))),str(rng.choice(list(PROMOTERS))),float(rng.uniform(.55,1.08)),str(rng.choice(list(clock_ids))),"retrospective")); i+=1
    return out


def generate_car_gmp_benchmark(outdir:str|Path,parent_frozen_path:str|Path,seed=101,n_donors=24):
    outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True); parent_frozen_path=Path(parent_frozen_path)
    clocks=build_clock_profiles(parent_frozen_path); (outdir/"metabolic_clock_profiles.json").write_text(json.dumps(clocks,indent=2))
    donors=donor_table(n_donors,seed); ids=donors.donor_id.to_numpy().copy(); rng=np.random.default_rng(seed+5); rng.shuffle(ids); prospective=list(ids[-6:]); retrospective=list(ids[:-6])
    donors.to_csv(outdir/"car_gmp_donors.csv",index=False)
    cars=retrospective_cars(clocks.keys(),seed+2,96); pd.DataFrame([c.to_dict() for c in cars]).to_csv(outdir/"retrospective_car_catalog.csv",index=False)
    oracle=SyntheticCARGMPOracle(seed=83); rows=[]
    for d in retrospective:
        donor=donors[donors.donor_id==d].iloc[0].to_dict()
        for car in cars:
            o=oracle.evaluate(car,donor,clocks[car.metabolic_program_id]); rows.append({"donor_id":d,"car_id":car.car_id,**o})
    pd.DataFrame(rows).to_csv(outdir/"retrospective_car_gmp_outcomes.csv",index=False)
    # Predefined receptor baselines are evaluated only later on prospective donors in the release gate.
    pd.DataFrame([b.to_dict() for b in PREDEFINED_BASELINES]).to_csv(outdir/"predefined_receptor_baselines.csv",index=False)
    manifest={"release":"0.6.0","parent_release":"0.5.0","dataset_id":"causamyelo_demo_v0.6.0","synthetic_demo":True,"retrospective_donors":retrospective,"prospective_donors":prospective,"retrospective_car_count":len(cars),"clock_profile_count":len(clocks),"parent_clock_freeze_ref":"reports/generated_programs_frozen.json","prospective_outcomes_hidden_from_generator":True,"truth_boundary":"All CAR, structure, manufacturing, differentiated-function, and prospective results in this bundled demo are deterministic synthetic software-validation outputs. No biological CAR sequence, structure, efficacy, safety, or manufacturing claim is made."}
    (outdir/"manifest_v060.json").write_text(json.dumps(manifest,indent=2)); return manifest,cars,clocks
