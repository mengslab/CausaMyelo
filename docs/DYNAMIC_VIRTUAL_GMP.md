# Dynamic Virtual GMP — v0.3.0

## Purpose

CausaMyelo v0.3.0 replaces the primarily feature-based future-state predictor of v0.2.0 with an **irregular-time latent state model**. The model is designed to answer:

> Given the present GMP state, lineage history, donor baseline state and a prescribed temporal intervention, what state is expected next and how does the trajectory evolve under recursive or counterfactual rollout?

## State definition

The auditable state contains 30 continuous variables spanning:

- MPO/redox;
- IRE1α–XBP1;
- PERK–ATF4–CHOP;
- ATF6;
- NRF2;
- AMPK/mTOR;
- mitochondrial state;
- lipid state;
- clock coherence;
- resilience;
- expansion/differentiation outcomes;
- colony/lineage fidelity;
- lineage-barcode diversity and bias.

The state is standardized and compressed to a 16-dimensional PCA latent state `z(t)`.

## Irregular-time dynamics

For every adjacent pair of observations:

```text
z(t) + prescribed schedule + donor latent + Δt
                    ↓
                 dz/dt
                    ↓
z(t + Δt) = z(t) + (dz/dt) × Δt
```

The transition model receives explicit 12 h and 24 h sine/cosine bases and intervention descriptors. No fixed sampling interval is assumed.

## Phenotype-rate readout

A low-dimensional state decoder can underrepresent small phenotype differences. v0.3.0 therefore learns an auditable parallel rate readout from the same transition context for:

- expansion (log growth rate);
- differentiation change rate;
- resilience change rate;
- lineage-fidelity change rate;
- terminal-UPR change rate.

These readouts are fed back into the decoded state before the next recursive step.

## Lineage history

Raw barcodes remain in `data/demo/lineage_barcodes.csv` and are summarized into:

- clone entropy;
- effective clone count;
- top-clone fraction;
- monocyte lineage bias;
- granulocyte lineage bias;
- lagged and delta history variables.

Keeping the raw and derived evidence separate from the latent state preserves auditability.

## Donor latent variables

The donor encoder is fitted only on training donors. For any donor—including an unseen donor—it derives a latent vector from early control observations (0–12 h). Donor ID is never supplied as a predictive feature.

## Counterfactual rollout

The synthetic intervention `MPOi_XBP1_phase_pulsed` is excluded from fitting. CausaMyelo must compose knowledge learned from individual MPO- and XBP1-directed schedules to predict this combined phase-shifted pulsed schedule.

## Uncertainty

Separate calibration donors are used for split-conformal absolute-residual intervals. v0.3.0 reports empirical coverage for held-out one-step predictions. Recursive rollout uncertainty propagation is not yet claimed.

## Expansion-resilience window

The software demo defines a resilient observation when:

- `resilience_index >= 0.43`;
- `lineage_fidelity >= 0.68`;
- `terminal_upr <= 0.46`.

The implementation returns contiguous intervals, total resilient hours and the fraction of resilient observations. These thresholds are synthetic validation contracts, not biological cutoffs.
