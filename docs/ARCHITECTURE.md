# Architecture

## Small enough to trust during a live demo

One FastAPI process serves a compiled React/TypeScript SPA and `/api` on the same origin. Browser calls use relative URLs; no external app backend or hard-coded browser localhost is used. The Vite development server proxies API calls locally for development only.

```
web/src/App.tsx         Studio, memory, learning lab, timeline and forms
web/src/api.ts         Authenticated same-origin client and exports
backend/guardian/
  main.py              HTTP endpoints, auth, budgets, GitHub import, static files
  security.py          Session signing, redaction, in-process rate limits
  store.py             Scoped SQLite JSON records + sessions
  detectors.py         Unified diff validation, deterministic evidence and policy
  engine.py            Recall/applicability/review/comparison/outcome/check loop
  providers.py         Hindsight/Groq HTTP adapters, explicit failure states
  models.py            Strict, bounded request schemas
  fixtures.py          Labeled synthetic incidents and trusted regression code
```

## Ownership and persistence

Every incident/review/event is saved with a workspace ID. Reads and updates are scoped by that ID. The ID comes from a signed bearer session that must also exist in the SQLite sessions table and be unexpired. Missing/invalid credentials return 401, never shared demo access. No unknown-record read creates a resource.

The generated signing key is a file under the data directory. Back it up with SQLite. Secrets for providers are either environment variables or process-memory values associated with a workspace. They are excluded from exports.

The Hindsight bank name is a sanitized configured prefix plus a SHA256-derived workspace suffix. Recall/reflect additionally use `all_strict` service/environment tags. Local applicability checks still apply after remote retrieval. Unknown cloud-only facts are visible as returned facts but cannot become an enforced numeric constraint without a linked local incident.

## Honest state machines

Incident: `active → superseded | retired`.

Cloud retention: `local_only → syncing → accepted → confirmed`, with independent `error` or `needs_sync` states. `accepted` is asynchronous API acknowledgment; `confirmed` requires document-linked recall. A crashed process can leave a syncing state; manual retry is safe because document IDs are stable. Re-syncing replaces the source document rather than minting a duplicate incident ID.

Review: parse input → derive base evidence → optional recall → scope/verification gate → deterministic decision → optional independent reflect/Groq narration → persist result. Providers cannot change the policy or invoke tools from their text output.

Feedback: acceptance/rejection and observed outcome are separate. Unknown outcomes remain unverified. Passed/failed reports are labeled human-confirmed, not application-run or production-verified. Failed remedies are added to future experience.

## Trusted regression execution

Only exact, canonical hashes of two bundled inference diffs are allowed. The runner also requires an applicable active lesson with an explicit worker bound. It writes a small known JSON configuration and a fixed Python check into a new temporary directory, runs the check with isolated Python, generates a numeric-only configuration patch, calls `git apply --check`, applies it, and reruns the same check.

No arbitrary uploaded repository, model-generated script, shell command, user path, or GitHub PR test is executed. Subprocesses have five-second timeouts, fixed arguments, sanitized environments, and bounded outputs. Passing means the selected configuration satisfies the selected recorded fixture policy—nothing broader.

## Known engineering tradeoffs

- SQLite + a single Uvicorn worker suit a solo local demo or small persistent deployment. Authentication, distributed limits, key storage, migrations, record deletion, and cloud operation polling are not production-complete.
- Unified diffs provide only visible hunks, not full dataflow/AST/service topology. Nonstandard configuration and multiline SQL need manual inspection.
- Retrieval and async ingestion are eventually consistent. Failures are surfaced; no synthetic cloud replacement is substituted.
- Supersession within a scope retires the old local lesson immediately, but cloud reprocessing is asynchronous. Current-policy enforcement still gates against local active state. Reflection is advisory and may expose historical context; inspect its cited evidence.
- Groq prose is explicitly secondary. Untrusted diff/log/memory content is identified as data in prompts; no guarantee of perfect prompt-injection resistance is claimed.


## Release desk and CI reports (v2.1)

The release UI derives milestones from actual local/cloud states and current-tab comparison evidence. `guardian.reporting` derives six non-additive factor lenses, bounded exit dispositions, and authenticated Markdown reports from stored runs. `scripts/preflight.py` calls an existing workspace, refuses redirects/insecure remote HTTP, marks known non-text/omitted diff context incomplete, and returns explicit 0/1/2 statuses. No new arbitrary-code execution, remote PR mutation, or database migration was introduced. See `docs/CI_PREFLIGHT.md`.
