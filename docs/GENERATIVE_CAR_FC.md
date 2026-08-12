# Generative CAR-Fc — v0.7.0

## Objective

Generate CAR-Fc therapeutic candidates as integrated myeloid-cell programs rather than optimizing Fc architecture independently of CAR-GMP state.

A design contains:

`CAR architecture + metabolic-clock context + Fc architecture + FcR profile + linker geometry + glyco-state + receptor density + persistence program`.

## Benefit outputs

1. direct engineered-myeloid phagocytosis
2. host-phagocyte recruitment
3. APC antigen acquisition
4. cross-presentation
5. endogenous T-cell activation
6. persistence / host-handoff support
7. Antigen Routing Score

## Liability outputs

1. inflammatory liability
2. off-target liability

The generator uses a penalty-aware score, but candidate release requires hard liability thresholds so benefit cannot numerically compensate for unsafe synthetic liability.

## FcR model

The bundled `LocalFcRInteractionModel` returns activating and inhibitory interaction scores, their ratio, host-phagocyte engagement, and APC-capture potential. These are deterministic proxy quantities only.

## Host APC model

The bundled `HostAPCModel` maps direct phagocytosis, FcR engagement, linker geometry, donor host context, and metabolic-clock state to antigen acquisition, cross-presentation and endogenous T-cell activation.

## Persistence

Persistence is represented as an explicit therapeutic design axis with window, host-handoff, persistence-risk and clearance-control coordinates. This permits future allogeneic-persistence and inducible-elimination models to attach without changing the top-level candidate schema.

## Prospective synthetic workflow

retrospective synthetic CAR-Fc outcomes -> surrogate training -> generative search -> safety-filtered candidate freeze -> SHA-256 freeze -> hidden prospective donor outcome evaluation -> predefined baseline comparison -> release gate.
