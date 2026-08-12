from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd

STATE_NAMES = ["Early_GMP", "Cycling_GMP", "Stress_Adaptive_GMP", "Mono_Primed", "Gran_Primed"]
SOURCES = ["cord_blood", "bone_marrow", "mobilized_peripheral_blood"]
CONDITIONS = [
    "control", "MPOi_continuous", "MPOi_pulsed", "XBP1_continuous", "XBP1_pulsed",
    "MPOi_XBP1_phase_pulsed",  # deliberately held out from model fitting for intervention generalization
]
UNSEEN_INTERVENTION = "MPOi_XBP1_phase_pulsed"


def _pulse(t: float, period: float = 12.0, width: float = 3.0, phase: float = 0.0) -> float:
    return float(((t - phase) % period) < width)


def _condition_inputs(condition: str, t: float) -> tuple[float, float]:
    mpo_i = xbp1_i = 0.0
    if condition == "MPOi_continuous":
        mpo_i = 0.50
    elif condition == "MPOi_pulsed":
        mpo_i = 0.80 * _pulse(t, 12.0, 3.0, 0.0)
    elif condition == "XBP1_continuous":
        xbp1_i = 0.40
    elif condition == "XBP1_pulsed":
        xbp1_i = 0.76 * _pulse(t, 12.0, 3.0, 3.0)
    elif condition == UNSEEN_INTERVENTION:
        # Combination schedule absent from training. Components are individually observed.
        mpo_i = 0.72 * _pulse(t, 12.0, 2.5, 0.0)
        xbp1_i = 0.68 * _pulse(t, 12.0, 2.5, 4.5)
    return mpo_i, xbp1_i


def _clip(x: float, lo: float = 0.02, hi: float = 0.98) -> float:
    return float(np.clip(x, lo, hi))


def _irregular_times(rng: np.random.Generator, max_h: float = 72.0) -> list[float]:
    t = 0.0
    out = [t]
    while t < max_h:
        dt = float(rng.choice([2.0, 2.5, 3.0, 3.5, 4.5, 6.0], p=[.08, .12, .32, .18, .18, .12]))
        t = min(max_h, t + dt)
        if t <= out[-1] + 1e-9:
            break
        out.append(round(t, 2))
        if t >= max_h:
            break
    return out


def _barcode_features(weights: np.ndarray, lineage_bias: np.ndarray, differentiation: float) -> dict[str, float]:
    p = weights / weights.sum()
    entropy = float(-(p * np.log(p + 1e-12)).sum() / np.log(len(p)))
    effective = float(np.exp(-(p * np.log(p + 1e-12)).sum()))
    mono = float(np.sum(p * np.clip(0.5 + lineage_bias * differentiation, 0, 1)))
    gran = float(np.sum(p * np.clip(0.5 - lineage_bias * differentiation, 0, 1)))
    return {
        "clone_entropy": entropy,
        "effective_clone_count": effective,
        "top_clone_fraction": float(p.max()),
        "mono_clone_fraction": mono,
        "gran_clone_fraction": gran,
    }


def generate_demo(outdir: str | Path, seed: int = 31, n_donors: int = 20, cells_per_sample: int = 8, n_barcodes: int = 40):
    """Generate deterministic irregular-time synthetic data for v0.3.0 software validation.

    The dataset is intentionally synthetic. It provides known dynamic structure for testing irregular-time
    latent transitions, lineage-history encoding, donor-latent inference, counterfactual rollouts, and
    uncertainty calibration. It is not biological or therapeutic evidence.
    """
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    donors=[]; experiments=[]; samples=[]; temporal=[]; reporters=[]; summary=[]; barcodes=[]
    meta=[]; rna=[]; atac=[]; protein=[]; metab=[]; lipid=[]; functional=[]
    cid = 0

    for d in range(n_donors):
        donor=f"D{d:02d}"; src=SOURCES[d % len(SOURCES)]
        phase12=float(rng.uniform(-1.4,1.4)); phase24=float(rng.uniform(-2.5,2.5))
        donor_res=float(rng.normal(0,0.085)); donor_diff=float(rng.normal(0,0.035))
        source_bias={"cord_blood":0.08,"bone_marrow":0.0,"mobilized_peripheral_blood":0.045}[src]
        donors.append({"donor_id":donor,"source_type":src,"cohort":"synthetic_v030","phase12_offset_h":phase12,"phase24_offset_h":phase24,"hidden_donor_resilience":donor_res})

        # Shared clone identities per donor; condition-specific weights evolve from the same ancestral pool.
        clone_ids=[f"{donor}_BC{i:03d}" for i in range(n_barcodes)]
        ancestral=rng.dirichlet(np.ones(n_barcodes)*1.8)
        lineage_bias=rng.normal(0,0.65,n_barcodes)
        growth_bias=rng.normal(0,0.05,n_barcodes)

        for ci,condition in enumerate(CONDITIONS):
            exp_id=f"EXP_{donor}_{ci:02d}"
            experiments.append({"experiment_id":exp_id,"donor_id":donor,"condition":condition,"protocol_name":"SCF_2i_IG_dynamic_virtual_gmp_demo","time_unit":"hour","schedule_type":"pulsed" if "pulsed" in condition else ("continuous" if "continuous" in condition else "none")})
            times=_irregular_times(rng)
            expansion=max(1.0,1.02+rng.normal(0,.012)); differentiation=_clip(.16+donor_diff+rng.normal(0,.018),.05,.75)
            prev_res=0.0; clone_w=ancestral.copy()

            for ti,t in enumerate(times):
                dt=0.0 if ti==0 else t-times[ti-1]
                mpo_i,xbp1_i=_condition_inputs(condition,t)
                c12=np.cos(2*np.pi*(t-phase12)/12.0); s12=np.sin(2*np.pi*(t-phase12)/12.0)
                c24=np.cos(2*np.pi*(t-phase24)/24.0); s24=np.sin(2*np.pi*(t-phase24)/24.0)
                noise=lambda sd=.025: float(rng.normal(0,sd))

                mpo=_clip(.60+.12*c24-.56*mpo_i+noise(.03))
                ros=_clip(.38+.43*mpo-.15*c12-.07*donor_res+noise(.03))
                redox=_clip(.67-.40*ros+.13*c12+.08*source_bias+noise(.025))
                ire1a=_clip(.46+.15*c12+.32*xbp1_i+.11*redox+noise(.025))
                xbp1s=_clip(.44+.49*ire1a+.15*c12+.18*xbp1_i+noise(.025))
                perk=_clip(.29+.31*ros+.11*(1-redox)+noise(.025))
                atf4=_clip(.27+.44*perk+.05*s12+noise(.025))
                chop=_clip(.12+.48*perk+.23*atf4-.21*xbp1s+noise(.02))
                atf6=_clip(.42+.18*c12+.17*redox+noise(.025))
                nrf2=_clip(.37+.28*ros+.18*redox+.05*c24+noise(.025))
                ampk=_clip(.45+.13*c24+.13*(1-ros)+noise(.025))
                mtor=_clip(.48-.19*ampk+.09*c24+.05*source_bias+noise(.025))
                mito_p=_clip(.52+.18*redox+.13*ampk-.15*ros+.08*c24+noise(.025))
                ocr=_clip(.47+.31*mito_p+.12*ampk-.15*chop+noise(.025))
                lipid_stress=_clip(.31+.21*mtor+.18*ros-.12*ampk-.10*c12+noise(.025))
                phospho=_clip(.52+.20*xbp1s+.12*atf6-.18*lipid_stress+noise(.025))
                coherence=_clip(.50+.18*(c12**2)+.12*(c24**2)+.10*redox-.08*chop+noise(.018))
                adaptive=(xbp1s+atf6+nrf2)/3.0; terminal=(perk+atf4+chop)/3.0; mito=(mito_p+ocr)/2.0
                resilience=(.25*adaptive+.18*redox+.18*mito+.10*phospho+.10*coherence-.12*terminal-.08*lipid_stress+donor_res+source_bias)

                if ti>0:
                    momentum=(resilience-prev_res)/max(dt,1e-6)
                    pulse_bonus=.010*(mpo_i>0 and "pulsed" in condition)+.012*(xbp1_i>0 and "pulsed" in condition)
                    growth_rate_h=(.0068+.017*resilience+.010*momentum+.0055*c12+.003*c24+ pulse_bonus-.010*chop-.007*lipid_stress+noise(.0025))
                    expansion*=float(np.exp(np.clip(growth_rate_h*dt,-.05,.15)))
                    diff_rate_h=(.0032+.0085*terminal+.008*lipid_stress+.006*mtor-.009*adaptive-.0075*mito+.0055*s12-.004*c24-.008*momentum+noise(.0022))
                    differentiation=_clip(differentiation+diff_rate_h*dt,.04,.93)
                prev_res=resilience

                # Clone dynamics: resilience preserves diversity; differentiation selects lineage-biased clones.
                if ti>0:
                    clone_score=(growth_bias + .020*resilience - .035*differentiation*np.abs(lineage_bias) + .025*differentiation*lineage_bias*s12)
                    clone_w=clone_w*np.exp(np.clip(clone_score*dt,-.25,.25))
                    clone_w=np.maximum(clone_w,1e-8); clone_w/=clone_w.sum()
                bfeat=_barcode_features(clone_w,lineage_bias,differentiation)
                lineage_fidelity=_clip(.83+.13*resilience-.24*differentiation-.11*chop+.07*bfeat["clone_entropy"]+noise(.018))
                colony=_clip(.58+.20*resilience+.11*mito-.17*differentiation+.04*np.log1p(bfeat["effective_clone_count"])/4+noise(.02))

                sample_id=f"{donor}_{condition}_T{t:05.2f}".replace(".","p")
                samples.append({"sample_id":sample_id,"donor_id":donor,"experiment_id":exp_id,"time_h":t,"condition":condition,"source_type":src})
                temporal.append({"sample_id":sample_id,"donor_id":donor,"experiment_id":exp_id,"source_type":src,"condition":condition,"time_h":t,"delta_t_h":dt,
                    "schedule_mpo_input":mpo_i,"schedule_xbp1_input":xbp1_i,"mpo_activity":mpo,"ros":ros,"redox_balance":redox,"ire1a":ire1a,"xbp1s":xbp1s,"perk":perk,"atf4":atf4,"chop":chop,"atf6":atf6,"nrf2":nrf2,"ampk":ampk,"mtor":mtor,"mito_potential":mito_p,"ocr_reserve":ocr,"lipid_stress":lipid_stress,"phospholipid_balance":phospho,"adaptive_upr":adaptive,"terminal_upr":terminal,"mitochondrial_state":mito,"clock_coherence":coherence,"resilience_index":resilience})
                reporters.append({"sample_id":sample_id,"donor_id":donor,"condition":condition,"time_h":t,"MPO_redox_reporter":mpo+noise(.02),"XBP1s_reporter":xbp1s+noise(.02),"CHOP_reporter":chop+noise(.02),"ATF6_reporter":atf6+noise(.02),"NRF2_reporter":nrf2+noise(.02),"AMPK_reporter":ampk+noise(.02),"mTOR_reporter":mtor+noise(.02),"Mito_reporter":mito+noise(.02),"LipidStress_reporter":lipid_stress+noise(.02)})
                summary.append({"sample_id":sample_id,"donor_id":donor,"experiment_id":exp_id,"source_type":src,"condition":condition,"time_h":t,"expansion_fold":expansion,"differentiation_score":differentiation,"lineage_fidelity":lineage_fidelity,"colony_capacity":colony,**bfeat})
                for bi,bid in enumerate(clone_ids):
                    p=float(clone_w[bi]); mono_prob=_clip(.5+lineage_bias[bi]*differentiation*.25,0,1)
                    barcodes.append({"sample_id":sample_id,"donor_id":donor,"condition":condition,"time_h":t,"barcode_id":bid,"clone_fraction":p,"lineage_bias":float(lineage_bias[bi]),"mono_probability":mono_prob,"gran_probability":1-mono_prob})

                # Lightweight cell-level multimodal layer retained for schema/backward compatibility.
                state_probs=np.array([max(.04,.36-.20*differentiation),max(.04,.18+.10*resilience),max(.04,.15+.18*adaptive-.07*terminal),max(.04,.14+.20*differentiation*(.52+.08*s12)),max(.04,.14+.20*differentiation*(.48-.08*s12))]); state_probs/=state_probs.sum()
                for _ in range(cells_per_sample):
                    state=str(rng.choice(STATE_NAMES,p=state_probs)); cell=f"C{cid:08d}"; cid+=1
                    prog={"Early_GMP":.28,"Cycling_GMP":.16,"Stress_Adaptive_GMP":.04,"Mono_Primed":-.20,"Gran_Primed":-.19}[state]
                    adapt={"Early_GMP":-.08,"Cycling_GMP":.18,"Stress_Adaptive_GMP":.29,"Mono_Primed":-.04,"Gran_Primed":-.02}[state]
                    diff={"Early_GMP":-.08,"Cycling_GMP":-.04,"Stress_Adaptive_GMP":.02,"Mono_Primed":.23,"Gran_Primed":.27}[state]
                    meta.append({"cell_id":cell,"donor_id":donor,"sample_id":sample_id,"experiment_id":exp_id,"source_type":src,"condition":condition,"time_h":t,"state_label":state})
                    rna.append({"cell_id":cell,"KIT":max(0,1.4+prog-.45*differentiation+noise(.13)),"GATA2":max(0,1.3+prog-.35*differentiation+noise(.13)),"MKI67":max(0,.8+(.75 if state=="Cycling_GMP" else 0)+.22*resilience+noise(.15)),"XBP1":max(0,.7+1.05*xbp1s+adapt+noise(.12)),"HSPA5":max(0,.7+.90*adaptive+adapt+noise(.12)),"DDIT3":max(0,.35+.9*chop+noise(.11)),"ATF4":max(0,.4+.85*atf4+noise(.11)),"MPO":max(0,.45+1.1*mpo+(.6 if state=="Gran_Primed" else 0)+noise(.13)),"CYBB":max(0,.45+.9*ros+diff+noise(.12)),"PPARGC1A":max(0,.55+mito+noise(.12)),"PLIN2":max(0,.4+lipid_stress+diff+noise(.12)),"CSF1R":max(0,.25+(1.2 if state=="Mono_Primed" else 0)+diff+noise(.13)),"LST1":max(0,.25+(1.1 if state=="Mono_Primed" else 0)+diff+noise(.13)),"ELANE":max(0,.25+(1.25 if state=="Gran_Primed" else 0)+diff+noise(.13)),"GFI1":max(0,.3+(1.1 if state=="Gran_Primed" else 0)+diff+noise(.13))})
                    atac.append({"cell_id":cell,"KIT_enh":max(0,.8+prog-.35*differentiation+noise(.10)),"XBP1_enh":max(0,.55+xbp1s+noise(.10)),"HSPA5_enh":max(0,.55+adaptive+noise(.10)),"MPO_enh":max(0,.45+mpo+noise(.10)),"CSF1R_enh":max(0,.3+(1 if state=="Mono_Primed" else 0)+noise(.10)),"ELANE_enh":max(0,.3+(1 if state=="Gran_Primed" else 0)+noise(.10)),"OPEN_QUIESCENCE":max(0,.8+prog-.25*differentiation+noise(.10)),"OPEN_DIFFERENTIATION":max(0,.45+differentiation+diff+noise(.10))})
                    protein.append({"cell_id":cell,"CD34":max(0,.7+prog-.35*differentiation+noise(.10)),"KI67":max(0,.45+(.7 if state=="Cycling_GMP" else 0)+noise(.10)),"XBP1s":max(0,xbp1s+adapt+noise(.08)),"CHOP":max(0,chop+noise(.08)),"CD64":max(0,.2+(1 if state=="Mono_Primed" else 0)+noise(.09)),"CD66b":max(0,.2+(1 if state=="Gran_Primed" else 0)+noise(.09))})
                    metab.append({"cell_id":cell,"ATP":max(.05,.55+mito+noise(.07)),"lactate":max(.05,.35+.62*lipid_stress+.24*mtor+noise(.07)),"NADPH":max(.05,.45+.72*redox+.17*nrf2+noise(.07))})
                    lipid.append({"cell_id":cell,"TG_index":max(.05,.35+.82*lipid_stress+noise(.07)),"phospholipid_balance":max(.05,phospho+noise(.07))})
                    functional.append({"cell_id":cell,"ROS":max(.02,ros+noise(.06)),"OCR_reserve":max(.02,ocr+noise(.06))})

    tables={"donors":pd.DataFrame(donors),"experiments":pd.DataFrame(experiments),"samples":pd.DataFrame(samples),"metadata":pd.DataFrame(meta),"rna":pd.DataFrame(rna),"atac":pd.DataFrame(atac),"protein":pd.DataFrame(protein),"metabolomics":pd.DataFrame(metab),"lipidomics":pd.DataFrame(lipid),"functional":pd.DataFrame(functional),"temporal_state":pd.DataFrame(temporal),"reporters":pd.DataFrame(reporters),"sample_summary":pd.DataFrame(summary),"lineage_barcodes":pd.DataFrame(barcodes)}
    for name,df in tables.items(): df.to_csv(outdir/f"{name}.csv",index=False)
    manifest={"dataset_id":"causamyelo_demo_v0.3.0","release":"0.3.0","seed":seed,"synthetic":True,"time_unit":"hour","sampling":"irregular","n_donors":n_donors,"tables":{name:f"{name}.csv" for name in tables},"sample_level_tables":["donors","experiments","samples","temporal_state","reporters","sample_summary","lineage_barcodes"],"conditions":CONDITIONS,"unseen_intervention":UNSEEN_INTERVENTION,"note":"Deterministic synthetic software-validation dataset. It is not biological or therapeutic evidence."}
    (outdir/"manifest.json").write_text(json.dumps(manifest,indent=2))
    return manifest
