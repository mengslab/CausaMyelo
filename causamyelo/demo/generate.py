from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd

STATE_NAMES = ["Early_GMP", "Cycling_GMP", "Stress_Adaptive_GMP", "Mono_Primed", "Gran_Primed"]
SOURCES = ["cord_blood", "bone_marrow", "mobilized_peripheral_blood"]
CONDITIONS = ["control", "MPOi_continuous", "MPOi_pulsed", "XBP1_continuous", "XBP1_pulsed"]
TIMES_H = np.arange(0, 73, 3, dtype=float)


def _pulse(t: float, period: float = 12.0, width: float = 3.0, phase: float = 0.0) -> float:
    x = (t - phase) % period
    return float(x < width)


def _condition_inputs(condition: str, t: float) -> tuple[float, float]:
    """Return bounded MPO inhibition and XBP1 support inputs at time t."""
    mpo_i = 0.0
    xbp1_i = 0.0
    if condition == "MPOi_continuous":
        mpo_i = 0.55
    elif condition == "MPOi_pulsed":
        mpo_i = 0.82 * _pulse(t, period=12.0, width=3.0, phase=0.0)
    elif condition == "XBP1_continuous":
        xbp1_i = 0.42
    elif condition == "XBP1_pulsed":
        xbp1_i = 0.78 * _pulse(t, period=12.0, width=3.0, phase=3.0)
    return mpo_i, xbp1_i


def _softclip(x: float, lo: float = 0.02, hi: float = 0.98) -> float:
    return float(np.clip(x, lo, hi))


def generate_demo(outdir: str | Path, seed: int = 23, n_donors: int = 18, cells_per_sample: int = 18):
    """Generate a deterministic longitudinal synthetic GMP clock dataset.

    This dataset exists only to exercise CausaMyelo software contracts and validation logic.
    It is deliberately structured so future outcomes depend on present/lagged pathway states,
    allowing a leakage-safe dynamic model to be compared with a static endpoint baseline.
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    donors = []
    experiments = []
    samples = []
    temporal = []
    reporters = []
    sample_summary = []
    meta, rna, atac, protein, metab, lipid, functional = [], [], [], [], [], [], []

    cid = 0
    for d in range(n_donors):
        donor = f"D{d:02d}"
        src = SOURCES[d % len(SOURCES)]
        donor_phase12 = rng.uniform(-1.2, 1.2)
        donor_phase24 = rng.uniform(-2.0, 2.0)
        donor_resilience = rng.normal(0.0, 0.10)
        source_bias = {"cord_blood": 0.10, "bone_marrow": 0.0, "mobilized_peripheral_blood": 0.05}[src]
        donors.append({
            "donor_id": donor,
            "source_type": src,
            "cohort": "synthetic_v020",
            "phase12_offset_h": donor_phase12,
            "phase24_offset_h": donor_phase24,
        })

        for cond_idx, condition in enumerate(CONDITIONS):
            exp_id = f"EXP_{donor}_{cond_idx:02d}"
            experiments.append({
                "experiment_id": exp_id,
                "donor_id": donor,
                "condition": condition,
                "protocol_name": "SCF_2i_IG_temporal_clock_demo",
                "time_unit": "hour",
                "schedule_type": "pulsed" if "pulsed" in condition else ("continuous" if "continuous" in condition else "none"),
            })
            expansion = max(1.0, 1.02 + rng.normal(0, 0.015))
            differentiation = _softclip(0.18 + rng.normal(0, 0.025), 0.05, 0.8)
            prev_resilience = 0.0

            for ti, t in enumerate(TIMES_H):
                mpo_i, xbp1_i = _condition_inputs(condition, t)
                c12 = np.cos(2 * np.pi * (t - donor_phase12) / 12.0)
                s12 = np.sin(2 * np.pi * (t - donor_phase12) / 12.0)
                c24 = np.cos(2 * np.pi * (t - donor_phase24) / 24.0)
                s24 = np.sin(2 * np.pi * (t - donor_phase24) / 24.0)
                noise = lambda sd=0.03: rng.normal(0.0, sd)

                # Mechanistic software axes. Values are dimensionless synthetic scores, not biomarker claims.
                mpo_activity = _softclip(0.62 + 0.12 * c24 - 0.58 * mpo_i + noise(0.035))
                ros = _softclip(0.40 + 0.42 * mpo_activity - 0.16 * c12 - 0.08 * donor_resilience + noise(0.035))
                redox_balance = _softclip(0.66 - 0.42 * ros + 0.14 * c12 + 0.10 * source_bias + noise(0.03))
                ire1a = _softclip(0.48 + 0.16 * c12 + 0.34 * xbp1_i + 0.10 * redox_balance + noise(0.03))
                xbp1s = _softclip(0.46 + 0.48 * ire1a + 0.16 * c12 + 0.18 * xbp1_i + noise(0.03))
                perk = _softclip(0.30 + 0.32 * ros + 0.10 * (1 - redox_balance) + noise(0.03))
                atf4 = _softclip(0.28 + 0.44 * perk + 0.05 * s12 + noise(0.03))
                chop = _softclip(0.13 + 0.48 * perk + 0.24 * atf4 - 0.20 * xbp1s + noise(0.025))
                atf6 = _softclip(0.43 + 0.20 * c12 + 0.16 * redox_balance + noise(0.03))
                nrf2 = _softclip(0.38 + 0.30 * ros + 0.18 * redox_balance + 0.05 * c24 + noise(0.03))
                ampk = _softclip(0.46 + 0.13 * c24 + 0.12 * (1 - ros) + noise(0.03))
                mtor = _softclip(0.48 - 0.20 * ampk + 0.09 * c24 + 0.06 * source_bias + noise(0.03))
                mito_potential = _softclip(0.52 + 0.18 * redox_balance + 0.13 * ampk - 0.16 * ros + 0.08 * c24 + noise(0.03))
                ocr_reserve = _softclip(0.48 + 0.30 * mito_potential + 0.12 * ampk - 0.16 * chop + noise(0.03))
                lipid_stress = _softclip(0.32 + 0.22 * mtor + 0.18 * ros - 0.12 * ampk - 0.10 * c12 + noise(0.03))
                phospholipid_balance = _softclip(0.52 + 0.20 * xbp1s + 0.12 * atf6 - 0.18 * lipid_stress + noise(0.03))
                clock_coherence = _softclip(0.50 + 0.20 * (c12 ** 2) + 0.12 * (c24 ** 2) + 0.10 * redox_balance - 0.08 * chop + noise(0.02))

                adaptive_upr = (xbp1s + atf6 + nrf2) / 3.0
                terminal_upr = (perk + atf4 + chop) / 3.0
                mitochondrial_state = (mito_potential + ocr_reserve) / 2.0
                resilience = (
                    0.24 * adaptive_upr + 0.18 * redox_balance + 0.18 * mitochondrial_state
                    + 0.10 * phospholipid_balance + 0.10 * clock_coherence
                    - 0.12 * terminal_upr - 0.08 * lipid_stress
                    + donor_resilience + source_bias
                )

                # Recursive outcomes: future change depends on current and lagged dynamic state.
                if ti > 0:
                    resilience_momentum = resilience - prev_resilience
                    pulse_bonus = 0.028 * (mpo_i > 0 and condition.endswith("pulsed")) + 0.032 * (xbp1_i > 0 and condition.endswith("pulsed"))
                    growth_rate_3h = (
                        0.020 + 0.052 * resilience + 0.030 * resilience_momentum + 0.018 * c12
                        + 0.010 * c24 + pulse_bonus - 0.032 * chop - 0.022 * lipid_stress + noise(0.009)
                    )
                    expansion *= float(np.exp(np.clip(growth_rate_3h, -0.04, 0.12)))
                    diff_delta = (
                        0.010 + 0.028 * terminal_upr + 0.026 * lipid_stress + 0.020 * mtor
                        - 0.030 * adaptive_upr - 0.024 * mitochondrial_state
                        + 0.020 * s12 - 0.016 * c24 - 0.026 * resilience_momentum + noise(0.008)
                    )
                    differentiation = _softclip(differentiation + diff_delta, 0.05, 0.92)
                prev_resilience = resilience

                lineage_fidelity = _softclip(0.82 + 0.12 * resilience - 0.25 * differentiation - 0.12 * chop + noise(0.02))
                colony_capacity = _softclip(0.58 + 0.20 * resilience + 0.12 * mitochondrial_state - 0.18 * differentiation + noise(0.025))

                sample_id = f"{donor}_{condition}_T{int(t):03d}"
                samples.append({
                    "sample_id": sample_id, "donor_id": donor, "experiment_id": exp_id,
                    "time_h": t, "condition": condition, "source_type": src,
                })
                temporal.append({
                    "sample_id": sample_id, "donor_id": donor, "experiment_id": exp_id, "source_type": src,
                    "condition": condition, "time_h": t, "schedule_mpo_input": mpo_i, "schedule_xbp1_input": xbp1_i,
                    "mpo_activity": mpo_activity, "ros": ros, "redox_balance": redox_balance,
                    "ire1a": ire1a, "xbp1s": xbp1s, "perk": perk, "atf4": atf4, "chop": chop,
                    "atf6": atf6, "nrf2": nrf2, "ampk": ampk, "mtor": mtor,
                    "mito_potential": mito_potential, "ocr_reserve": ocr_reserve,
                    "lipid_stress": lipid_stress, "phospholipid_balance": phospholipid_balance,
                    "adaptive_upr": adaptive_upr, "terminal_upr": terminal_upr,
                    "mitochondrial_state": mitochondrial_state, "clock_coherence": clock_coherence,
                    "resilience_index": resilience,
                })
                reporters.append({
                    "sample_id": sample_id, "donor_id": donor, "condition": condition, "time_h": t,
                    "MPO_redox_reporter": mpo_activity + rng.normal(0, 0.025),
                    "XBP1s_reporter": xbp1s + rng.normal(0, 0.025),
                    "CHOP_reporter": chop + rng.normal(0, 0.025),
                    "ATF6_reporter": atf6 + rng.normal(0, 0.025),
                    "NRF2_reporter": nrf2 + rng.normal(0, 0.025),
                    "AMPK_reporter": ampk + rng.normal(0, 0.025),
                    "mTOR_reporter": mtor + rng.normal(0, 0.025),
                    "Mito_reporter": mitochondrial_state + rng.normal(0, 0.025),
                    "LipidStress_reporter": lipid_stress + rng.normal(0, 0.025),
                })
                sample_summary.append({
                    "sample_id": sample_id, "donor_id": donor, "experiment_id": exp_id, "source_type": src,
                    "condition": condition, "time_h": t, "expansion_fold": expansion,
                    "differentiation_score": differentiation, "lineage_fidelity": lineage_fidelity,
                    "colony_capacity": colony_capacity,
                })

                # Cell-level multimodal observations centered on the longitudinal sample state.
                state_probs = np.array([
                    max(0.05, 0.34 - 0.18 * differentiation),
                    max(0.05, 0.18 + 0.12 * resilience),
                    max(0.05, 0.16 + 0.20 * adaptive_upr - 0.08 * terminal_upr),
                    max(0.05, 0.13 + 0.22 * differentiation * (0.52 + 0.10 * s12)),
                    max(0.05, 0.13 + 0.22 * differentiation * (0.48 - 0.10 * s12)),
                ])
                state_probs /= state_probs.sum()

                for _ in range(cells_per_sample):
                    state = rng.choice(STATE_NAMES, p=state_probs)
                    cell = f"C{cid:08d}"; cid += 1
                    state_offsets = {
                        "Early_GMP": (0.30, -0.10, -0.10),
                        "Cycling_GMP": (0.18, 0.22, -0.05),
                        "Stress_Adaptive_GMP": (0.05, 0.30, 0.04),
                        "Mono_Primed": (-0.22, -0.06, 0.24),
                        "Gran_Primed": (-0.20, -0.03, 0.28),
                    }
                    prog_off, adapt_off, diff_off = state_offsets[state]
                    meta.append({
                        "cell_id": cell, "donor_id": donor, "sample_id": sample_id, "experiment_id": exp_id,
                        "source_type": src, "condition": condition, "time_h": t, "state_label": state,
                    })
                    rna.append({
                        "cell_id": cell,
                        "KIT": max(0, 1.4 + prog_off - 0.45 * differentiation + rng.normal(0, .16)),
                        "GATA2": max(0, 1.3 + prog_off - 0.35 * differentiation + rng.normal(0, .16)),
                        "MKI67": max(0, 0.8 + (0.8 if state == "Cycling_GMP" else 0) + 0.25 * resilience + rng.normal(0, .18)),
                        "XBP1": max(0, 0.7 + 1.1 * xbp1s + adapt_off + rng.normal(0, .14)),
                        "HSPA5": max(0, 0.7 + 0.95 * adaptive_upr + adapt_off + rng.normal(0, .14)),
                        "DDIT3": max(0, 0.35 + 0.95 * chop + rng.normal(0, .13)),
                        "ATF4": max(0, 0.40 + 0.90 * atf4 + rng.normal(0, .13)),
                        "MPO": max(0, 0.45 + 1.15 * mpo_activity + (0.65 if state == "Gran_Primed" else 0) + rng.normal(0, .16)),
                        "CYBB": max(0, 0.45 + 0.95 * ros + diff_off + rng.normal(0, .15)),
                        "PPARGC1A": max(0, 0.55 + 1.05 * mitochondrial_state + rng.normal(0, .14)),
                        "PLIN2": max(0, 0.40 + 1.05 * lipid_stress + diff_off + rng.normal(0, .14)),
                        "CSF1R": max(0, 0.25 + (1.35 if state == "Mono_Primed" else 0) + diff_off + rng.normal(0, .15)),
                        "LST1": max(0, 0.25 + (1.25 if state == "Mono_Primed" else 0) + diff_off + rng.normal(0, .15)),
                        "ELANE": max(0, 0.25 + (1.40 if state == "Gran_Primed" else 0) + diff_off + rng.normal(0, .15)),
                        "GFI1": max(0, 0.30 + (1.20 if state == "Gran_Primed" else 0) + diff_off + rng.normal(0, .15)),
                    })
                    atac.append({
                        "cell_id": cell,
                        "KIT_enh": max(0, 0.8 + prog_off - 0.35 * differentiation + rng.normal(0, .12)),
                        "XBP1_enh": max(0, 0.55 + xbp1s + rng.normal(0, .12)),
                        "HSPA5_enh": max(0, 0.55 + adaptive_upr + rng.normal(0, .12)),
                        "MPO_enh": max(0, 0.45 + mpo_activity + rng.normal(0, .12)),
                        "CSF1R_enh": max(0, 0.30 + (1.0 if state == "Mono_Primed" else 0) + rng.normal(0, .12)),
                        "ELANE_enh": max(0, 0.30 + (1.0 if state == "Gran_Primed" else 0) + rng.normal(0, .12)),
                        "OPEN_QUIESCENCE": max(0, 0.8 + prog_off - 0.25 * differentiation + rng.normal(0, .12)),
                        "OPEN_DIFFERENTIATION": max(0, 0.45 + differentiation + diff_off + rng.normal(0, .12)),
                    })
                    protein.append({
                        "cell_id": cell, "CD34": max(0, 0.7 + prog_off - 0.35 * differentiation + rng.normal(0, .12)),
                        "KI67": max(0, 0.45 + (0.75 if state == "Cycling_GMP" else 0) + rng.normal(0, .12)),
                        "XBP1s": max(0, xbp1s + adapt_off + rng.normal(0, .10)),
                        "CHOP": max(0, chop + rng.normal(0, .10)),
                        "CD64": max(0, 0.20 + (1.05 if state == "Mono_Primed" else 0) + rng.normal(0, .11)),
                        "CD66b": max(0, 0.20 + (1.05 if state == "Gran_Primed" else 0) + rng.normal(0, .11)),
                    })
                    metab.append({
                        "cell_id": cell, "ATP": max(0.05, 0.55 + mitochondrial_state + rng.normal(0, .09)),
                        "lactate": max(0.05, 0.35 + 0.65 * lipid_stress + 0.25 * mtor + rng.normal(0, .08)),
                        "NADPH": max(0.05, 0.45 + 0.75 * redox_balance + 0.18 * nrf2 + rng.normal(0, .08)),
                    })
                    lipid.append({
                        "cell_id": cell, "TG_index": max(0.05, 0.35 + 0.85 * lipid_stress + rng.normal(0, .08)),
                        "phospholipid_balance": max(0.05, phospholipid_balance + rng.normal(0, .08)),
                    })
                    functional.append({
                        "cell_id": cell, "ROS": max(0.02, ros + rng.normal(0, .07)),
                        "OCR_reserve": max(0.02, ocr_reserve + rng.normal(0, .07)),
                    })

    tables = {
        "donors": pd.DataFrame(donors), "experiments": pd.DataFrame(experiments), "samples": pd.DataFrame(samples),
        "metadata": pd.DataFrame(meta), "rna": pd.DataFrame(rna), "atac": pd.DataFrame(atac), "protein": pd.DataFrame(protein),
        "metabolomics": pd.DataFrame(metab), "lipidomics": pd.DataFrame(lipid), "functional": pd.DataFrame(functional),
        "temporal_state": pd.DataFrame(temporal), "reporters": pd.DataFrame(reporters), "sample_summary": pd.DataFrame(sample_summary),
    }
    for name, df in tables.items():
        df.to_csv(outdir / f"{name}.csv", index=False)

    manifest = {
        "dataset_id": "causamyelo_demo_v0.2.0",
        "release": "0.2.0",
        "seed": seed,
        "synthetic": True,
        "time_unit": "hour",
        "sampling_interval_h": 3,
        "tables": {name: f"{name}.csv" for name in tables},
        "sample_level_tables": ["donors", "experiments", "samples", "temporal_state", "reporters", "sample_summary"],
        "conditions": CONDITIONS,
        "note": "Deterministic synthetic software-validation dataset. It is not biological or therapeutic evidence.",
    }
    (outdir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest
