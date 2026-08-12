# v1.1 application API

Core endpoints:
- `GET /api/health`
- `GET /api/status`
- `GET/POST /api/projects`
- `GET /api/datasets`
- `GET /api/datasets/GSE150344`
- `GET /api/gmp/reference`
- `GET /api/models`
- `GET /api/jobs`
- `POST /api/publication/export`
- `GET /api/publication/bundles`

The API is served by FastAPI and is the boundary between the React client and the scientific Python core. Heavy Baker/IPD generative backends are intentionally not executed inside the API process; typed backend adapters and isolated execution profiles are planned for beta.

# v1.1.0-beta Baker GenAI Studio additions

## Model/runtime introspection
- `GET /api/genai/adapters`
- `GET /api/genai/environment`
- `GET /api/genai/discover`
- `GET /api/genai/environment/{model_id}/instructions`

## Resource management
- `POST /api/genai/source/install`
- `POST /api/genai/source/path`
- `POST /api/genai/environment/setup`
- `POST /api/genai/checkpoint/register`
- `POST /api/genai/container/register`
- `POST /api/genai/database/register`

## Execution
- `POST /api/genai/preview`
- `POST /api/genai/run`
- `GET /api/genai/runs`
- `GET /api/genai/evidence`

All write operations are designed for a trusted local research workstation. v1.1.0-beta is not a hardened multi-tenant service and should not be exposed directly to an untrusted network.

# v1.1.0-rc Integrated Therapeutic Design Studio

Read endpoints:

- `GET /api/design/context`
- `GET /api/design/sessions`
- `GET /api/design/sessions/{session_id}`
- `GET /api/design/sessions/{session_id}/evidence`
- `GET /api/design/sessions/{session_id}/provenance`
- `GET /api/design/performance`

Write endpoints:

- `POST /api/design/sessions`
- `POST /api/design/sessions/{session_id}/configure`
- `POST /api/design/sessions/{session_id}/evaluate`
- `POST /api/design/sessions/{session_id}/select`
- `POST /api/design/sessions/{session_id}/freeze`
- `POST /api/design/sessions/{session_id}/figures`
- `POST /api/design/sessions/{session_id}/report`

These endpoints are intended for the trusted local application. `freeze` produces a computational candidate handoff only and does not assert wet-lab execution or prospective validation.
