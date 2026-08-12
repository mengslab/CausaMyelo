# Third-party notices — CausaMyelo v1.1.0-rc

CausaMyelo provides adapters for independently licensed upstream software. The CausaMyelo release archive does not redistribute the reviewed third-party source archives or their model weights; users provide/install those packages locally.

| Package | Reviewed revision | Reviewed archive SHA-256 | License in supplied source | CausaMyelo role |
|---|---|---|---|---|
| NA-MPNN | `9fabc2482092b725e067969fba21297a806b6fda` | `de517ae5338be0da280ae7f1b32ef255887c0c7b302cbd7f88dcc938d271aad4` | MIT | structure-conditioned nucleic-acid design/specificity adapter |
| PLACER | `7dc5563300e7143582d85636bdd413d4c7688e9a` | `e39c25e38c7ec274d73ad103eb53436386a8c4adad917f4c33cb56f39efd2fa3` | BSD-3-Clause | protein-ligand conformational ensemble adapter |
| CA RFdiffusion | `11a3dfb08235c97985bc81accbc950b8848c1b06` | `932dd8eacd73195844a8cac106e96662bc6a9b8067a1ef86fc7aa11ea4fa9975` | MIT | motif-conditioned backbone-generation adapter |
| RFdiffusion All-Atom | `f913a19e16f30858ce7a724fe028475b1871319c` | `c1ccc30d6326159b70090cb2e5da5b24eac4ab053908cc3128092badfea96d3e` | BSD-family in supplied source | all-atom generative adapter |
| RoseTTAFold All-Atom | `d69ab3a73f8ede31a4cc005fbc076a341d848469` | `9f015f43dc971c9d1a2a6b59e5ce5e952f8756540404e5ecae2887d22d0fa27b` | BSD-family in supplied source | all-atom structure-prediction adapter |

Users remain responsible for reviewing and complying with each upstream package's license, checkpoint terms and any model/data-specific conditions. CausaMyelo records upstream provenance but does not supersede upstream licensing.

## v1.1.0 stable distribution policy
The public CausaMyelo stable archive does not bundle the reviewed Baker/IPD source ZIPs, checkpoints, model databases or CUDA environments. Adapters invoke user-provisioned copies. The environment manager records source/checkpoint provenance and readiness separately. Upstream licenses and model-use terms remain controlling for those external packages.

The stable frontend bundles local React/ReactDOM runtime files used by the application shell; their upstream license notices must be preserved in any redistribution.
