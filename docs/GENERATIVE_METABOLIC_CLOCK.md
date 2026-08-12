# Generative Metabolic Clock — v0.5.0

## Purpose

The v0.5.0 engine generates temporal intervention programs designed to move a Dynamic Virtual GMP toward a joint target state: scalable expansion, preserved lineage competence, and stronger downstream functional fitness.

## Representation

A generated program is an ordered set of bounded components:

`Program = {domain, action, target, dose-like demo parameter, start, duration, schedule, period, pulse width, phase}`

Domains are UPR, redox, metabolic, and cytokine.

## Search

The search is an evolutionary multi-objective procedure:

- initial constrained population;
- frozen program feature encoder;
- multi-output surrogate prediction;
- maximin-like joint score;
- elite retention;
- dose/timing/schedule/action mutation;
- novelty check against the retrospective program library;
- freeze of eight candidates.

## Temporal design features

The feature encoder includes component identity, dose, start, duration, integrated exposure, early exposure, late exposure, pulsed fraction, and selected cross-domain interactions. This makes timing an explicit design variable rather than an annotation.

## Cytokine handling

SCF, IL-3, and GM-CSF are represented as bounded abstract cytokine inputs in the synthetic benchmark. Their state effects are synthetic and must not be interpreted as experimental dosing recommendations.

## Frozen prospective synthetic evaluation

The synthetic oracle is queried only after selected candidates are serialized and hashed. The evaluation donors are absent from retrospective training. This provides a software-level prospective ordering contract.

## Truth boundary

All mechanistic coefficients and outcome values in the demo are synthetic. The release demonstrates architecture and generative workflow, not validated biological control of GMPs.
