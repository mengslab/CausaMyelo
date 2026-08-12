# CausaMyelo v1.1.0-rc — Integrated Therapeutic Design Studio

The RC turns the separate CausaMyelo analysis/design components into one project/session workflow. A design session persists the real state-reference selection, GMP state, CAR/CAR-Fc conditioning, optional GenAI run, structural evaluation source, whole-cell objective weights, Pareto results, selected candidate, candidate freeze, report, figure gallery and evidence IDs.

## Session state machine

`DATA_SELECTED → CONFIGURED → PARETO_EVALUATED → CANDIDATE_SELECTED → CANDIDATE_FROZEN`

The one-button UI route creates a new session, configures the default frozen CAR-Fc conditioning, evaluates the candidate pool, selects the top ranked candidate, freezes the stable `TherapeuticCandidate`, builds the gallery and generates the report.

## Evidence boundary

GSE150344 is real state-reference evidence. v0.x whole-cell values are synthetic software-validation artifacts. Baker outputs are computational model outputs. RC freezing is a computational handoff only.
