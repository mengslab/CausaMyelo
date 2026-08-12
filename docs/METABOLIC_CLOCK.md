# ER/UPR Metabolic Clock Module

v0.2.0 defines a computational clock state rather than asserting a fixed biological oscillator mechanism.

## State vector

`z_clock(t)` contains present values for MPO/redox, IRE1α-XBP1, PERK-ATF4-CHOP, ATF6, NRF2, AMPK/mTOR, mitochondrial and lipid axes plus a composite resilience coordinate.

## Rhythm representation

For each selected state/reporter series, the release fits:

`y(t) = mesor + a12 cos(2πt/12) + b12 sin(2πt/12) + a24 cos(2πt/24) + b24 sin(2πt/24)`

and exports amplitude, phase and harmonic R². This is a decomposition layer, not a rhythmicity-significance test.

## Temporal reporters

Synthetic reporters are included for MPO/redox, XBP1s, CHOP, ATF6, NRF2, AMPK, mTOR, mitochondrial state and lipid stress. Later releases can replace these with real live-cell reporters or longitudinal assay streams while preserving the same time-indexed contract.

## Resilience window

v0.2.0 stores a software-level `resilience_index` and reserves `TherapeuticCandidate.metabolic_clock.resilience_window` for future empirically calibrated thresholds. No biological cutoff is asserted in this release.
