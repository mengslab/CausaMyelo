# Docker profile

Build the CPU/core UI with `docker build -t causamyelo:1.1.0 .` and run with `docker run --rm -p 8765:8765 -v "$PWD/workspace:/opt/causamyelo/workspace" causamyelo:1.1.0`.

The core image intentionally excludes Baker/IPD source trees, model checkpoints, large RFAA databases and CUDA-specific dependencies. External GenAI backends are provisioned separately and registered through the Model/Environment Manager.
