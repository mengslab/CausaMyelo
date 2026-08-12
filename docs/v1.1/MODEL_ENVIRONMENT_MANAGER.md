# Model, checkpoint and environment manager

The Model Center tracks five independent dimensions:
1. adapter support;
2. reviewed source/archive provenance;
3. checkpoint presence;
4. runtime/environment readiness;
5. optional container/database resources.

Source archives can be discovered from local locations such as `~/Downloads` and installed into `workspace/genai/sources/`. ZIP extraction rejects path traversal.

Checkpoint registration records local paths; CausaMyelo does not redistribute Baker/IPD checkpoints outside the source packages supplied by the user. Container images and RFAA database roots are separately registered.

Environment creation is never silent. NA-MPNN and PLACER can expose explicit conda setup operations from the UI after user confirmation. Heavy backends expose setup instructions until their dedicated resource profiles are configured.
