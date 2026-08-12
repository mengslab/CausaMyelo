# Security

CausaMyelo v1.1.0-rc is a local research application and is not hardened as a multi-tenant internet service. The default FastAPI host is `127.0.0.1`. Do not expose the alpha server directly to an untrusted network.

Model checkpoints, user datasets, external containers, and future generative-AI adapters should be treated as untrusted inputs and validated before execution. Report security issues privately to the repository maintainer rather than opening a public issue with sensitive data.
