# CausaMyelo v1.1.0-alpha — UX application framework

## Purpose
v1.1.0-alpha changes CausaMyelo from a CLI-first research repository to a UI-first scientific application. The alpha release is a software/application milestone; it does not change the strict v1 biological platform status.

## Default experience
`sh run.sh` launches the FastAPI service and React interface, then opens the local browser. Full CLI/regression validation remains available with `sh run.sh --headless` and the alpha application gate with `sh run.sh --validate-alpha`.

## User workspaces
1. Home — readiness, real-data status, validation boundary.
2. Projects — file-backed scientific workspaces.
3. Data Explorer — real/public/synthetic/prospective separation.
4. GSE150344 Explorer — verified public metadata, samples, reference roles, and no-code materialize/build job.
5. GMP State — reference build status, transfer metrics when available, temporal lock.
6. Model Registry — CausaMyelo models plus clearly labeled planned Baker/IPD adapters.
7. Jobs — persisted task states and failure history.
8. Publication Studio — no-code figure export.

## Alpha exit criterion
A non-programmer can use GSE150344 and export a publication-grade GMP-state figure without touching Python.

The alpha gate requires the React/FastAPI shell, default GSE150344 project, verified real-data representation, model/job interfaces, publication bundle export, high-resolution output, provenance, central theme, and an explicit `NOT_VALIDATED` biological-platform status.

## React runtime note
The alpha distribution is deliberately usable without a Node.js build step. It pins React 18.3.1 and ReactDOM 18.3.1 UMD assets in the served page. Scientific data and figure exports remain local. A fully bundled TypeScript/Vite frontend with vendored production assets is a v1.1.0-beta gate.
