# Security boundaries and deployment checklist

## Included safeguards

- Expiring, HMAC-signed, database-backed bearer sessions; missing/invalid auth is rejected.
- Workspace predicates on every persisted incident/review/event read and update.
- Separate Hindsight banks by workspace and strict scope tags.
- No permissive CORS middleware; production UI/API share one origin.
- Bound request bodies (150 KB), diff size (45K characters), file count, record count, fields, and provider outputs.
- Per-process request budgets; login requests are limited by observed peer address. Do not interpret these as distributed production-grade abuse protection.
- Fixed-host public GitHub import; no arbitrary URL fetch or private token forwarding.
- No arbitrary repo/code execution; allowlisted configuration fixtures only.
- Pattern redaction before incident/review persistence and external model requests; input is not printed to server logs.
- Provider errors are generalized, not echoed with API keys; unexpected errors return a trace ID.
- No API credentials in workspace exports. Browser localStorage contains only the workspace bearer token, not provider keys.
- Container runs as a non-root user; health endpoint returns no provider secrets.

## Before a public demo

1. Set a long random `GUARDIAN_PASSWORD` if server-wide provider keys are configured. Demo mode without a password creates isolated workspaces, but is not account registration or a billing-abuse boundary.
2. Serve over HTTPS via your host/reverse proxy. Never send provider keys over untrusted HTTP.
3. Use low-budget, revocable hackathon credentials. Public shared infrastructure should not receive production credentials.
4. Use one application worker for this release. Scale-out requires distributed budgets/key storage/locks and a shared database design.
5. Mount durable storage and back up the **entire data directory**, including `.session-key`. Do not publish it.
6. Review provider data-processing policies before submitting proprietary changes or postmortems. Redaction does not detect every secret, PII field, or proprietary detail.
7. Do not expose a self-hosted Hindsight server without its own network/authentication protection.
8. Keep the browser profile containing the demo workspace token; export evidence before logging out.
9. Treat human-reported outcomes and LLM hypotheses according to their labels; neither is automated production verification.
10. Recheck dependency advisories before deployment; point-in-time scans are not a security guarantee.

## Not included

Enterprise accounts/RBAC, OAuth, encryption of the SQLite disk, credential vaulting, distributed rate limits, audit-log immutability, data-erasure workflow, workspace token recovery/import, billing isolation, arbitrary-repository sandboxes, production patch deployment, or a guarantee of prompt-injection immunity.

No autonomous action is taken on the source repository. Patches are downloadable evidence, not automatic merges.
