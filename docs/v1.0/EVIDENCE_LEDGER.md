# Evidence ledger

`evidence/v1.0.0_ledger.jsonl` is append-style, machine-readable claim provenance. Every strict criterion receives a row even when evidence is absent; absence is represented as `not_yet_supported`, never omitted.

Each real model-validation record should identify its task, dataset IDs, donor/context split, primary metric and baseline, pass/fail status, model-freeze hash and report reference. Public literature is `reference_only` unless it directly contains the preregistered CausaMyelo validation being claimed.
