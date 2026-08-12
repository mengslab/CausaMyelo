# CausaMyelo React frontend — v1.1.0-alpha.3

The alpha repository includes React source plus a directly served distribution under `frontend/dist/`.
To keep `sh run.sh` usable without Node.js, the alpha page pins React 18.3.1 and ReactDOM 18.3.1 as UMD runtime dependencies. The FastAPI server and all scientific data/figure export operations remain local. A fully bundled TypeScript/Vite build with vendored production assets is a beta gate.

## Offline runtime
alpha.3 serves React and ReactDOM from `dist/vendor/`. A user does not need Node.js, npm, or access to a JavaScript CDN to run the packaged UI. The source UI remains under `src/`; the beta milestone will move to a modern bundled TypeScript build while preserving offline release artifacts.
