# Release notes — CausaMyelo v1.1.0-alpha.1

This release changes CausaMyelo from a CLI-first repository to a UI-first application framework. `sh run.sh` launches a React/FastAPI workspace by default. GSE150344 is the first fully represented real public dataset, with no-code reference materialization/build and publication export.

### Added
- React/FastAPI shell and eight primary workspaces.
- Project store and default GSE150344 project.
- Real-data registry presentation and explicit cross-sectional/longitudinal boundary.
- No-code GSE150344 materialize/build job.
- GMP reference/transfer results interface.
- Model Registry with alpha CausaMyelo models and clearly labeled planned Baker/IPD adapters.
- File-backed jobs.
- Balanced semantic theme.
- Publication Studio and audit bundle.
- GitHub CI/contribution/security/third-party notices.

### Validation boundary
Application framework can pass its alpha software gate while the biological platform remains `NOT_VALIDATED`.

## alpha.2 UI bootstrap correction
The original alpha package loaded React and ReactDOM from an external CDN. On systems where that CDN is unavailable, FastAPI remained healthy but the page stayed at the startup screen because `React` was never defined. alpha.2 vendors the runtime inside the release, removes external runtime URLs, adds startup failure diagnostics, and adds regression tests that require local vendor assets.

## v1.1.0-alpha.3 Safari bootstrap hotfix

- Fingerprinted React, ReactDOM, and application assets prevent stale Safari cache reuse across alpha hotfixes.
- HTML/static responses use a no-store cache policy.
- Boot diagnostics distinguish asset load, bundle execution, and React render-commit stages.
- `/api/frontend-diagnostics` exposes the expected local asset manifest and hashes.
