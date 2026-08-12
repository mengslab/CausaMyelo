# GenAIAdapter API

Every external model implements the same lifecycle:

```text
readiness() -> BackendReadiness
plan(request, run_dir) -> CommandPlan
parse_outputs(request, run_id, run_dir, plan) -> GenAIResult
```

## Readiness
`BackendReadiness` separates:
- adapter availability;
- source availability;
- checkpoint availability;
- runtime/environment readiness;
- supported execution profiles;
- missing resources.

No single generic `installed=true` flag is used.

## Request
`GenAIRequest` contains the model, project, task, input path, execution profile, tunable parameters and optional candidate identity.

## Command planning
`CommandPlan` stores an argv vector, working directory, environment, output location and expected outputs. The UI can preview the exact plan before launching it.

## Result
`GenAIResult` contains artifacts, metrics, execution profile, command provenance and a truthfulness statement. CausaMyelo then validates the result into the stable `TherapeuticCandidate` schema.

## Extension contract
A new GenAI model should be added as an adapter, not by inserting model-specific branching throughout the UI/API. This is the compatibility layer intended for future protein, nucleic-acid, small-molecule, image and multimodal foundation/generative models.
