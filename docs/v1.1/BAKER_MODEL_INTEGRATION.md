# Baker/IPD package integration audit

v1.1.0-beta was developed against five user-supplied upstream source archives. Their exact archive SHA-256 values and reviewed source revisions are recorded in `manifests/genai/baker_package_manifest.json` and the build-time contract report in `reports/v1.1/beta/upstream_source_contracts.json`.

| Adapter | Reviewed entry point | Weight/resource model | Beta role |
|---|---|---|---|
| NA-MPNN | `inference/run.py` | bundled design + specificity checkpoints | operational integration target |
| PLACER | `run_PLACER.py` | bundled `PLACER_model_1.pt` | operational integration target |
| CA RFdiffusion | `rf_diffusion/run_inference.py` | external diffusion/refinement checkpoints + submodules | adapter ready |
| RFdiffusion All-Atom | `run_inference.py` | external weights + Apptainer image | adapter ready |
| RoseTTAFold All-Atom | `python -m rf2aa.run_inference` | external weights + large sequence/template DBs | adapter ready |

Third-party source trees and weights are not copied into the CausaMyelo release ZIP. The environment manager can discover the user's archives (including `~/Downloads`), install them into the local workspace, and record source/checkpoint provenance.

The build host did not contain the complete third-party inference environments. Therefore the release does not claim that full NA-MPNN or PLACER neural inference was executed during packaging. It validates the exact upstream source/checkpoint/CLI contracts and the environment-gated real launch path.
