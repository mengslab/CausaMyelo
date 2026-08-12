# Negative results and failures

CausaMyelo treats negative outcomes as evidence, not cleanup targets. Accepted records include no effect, failed assay, toxicity, off-target activity, manufacturing failure and other prespecified failures.

The v1 gate requires at least one real negative/failed experimental record and requires real closed-loop cycles to state whether negative results were included. Software failures are retained separately for audit but cannot satisfy this biological criterion.

Known software history: the first v0.8.0 property-only comparator release gate failed; the comparator definition was corrected without lowering the threshold. This is recorded as software provenance only.
