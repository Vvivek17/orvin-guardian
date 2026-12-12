# ORVIN Guardian

**Ship the change. Not the same mistake.**

A focused pre-merge engineering reliability agent that connects code changes to persistent incident experience. It remembers unsuccessful fixes, checks service/environment applicability, explains its evidence, and turns an approved lesson into a reproducible configuration guard.

This is a new, self-contained application: **React + TypeScript + FastAPI + SQLite + Hindsight + Groq**. No training job, GPU, Redis, or heavy ML stack is needed.

![ORVIN Guardian review studio](artifacts/01-review-studio.png)

## Start here

**Demo upgrade v2.1:** the complete `orvin-guardian-demo-upgrade.zip` adds Release desk, change-intelligence lenses, four scenarios, authenticated Markdown PR reports, and an optional CI client while preserving the original features. Read [DEMO_UPGRADE.md](DEMO_UPGRADE.md) before replacing a working copy. The honest [repository comparison](docs/REPOSITORY_COMPARISON.md) explains what was and was not adopted.

**Complete-package note:** the combined ZIP already includes all recall/model repairs and the rebuilt interface. No separate patch is required. If replacing an older local copy, follow [the upgrade guide](UPGRADE_FROM_OLDER_COPY.md) to keep your configuration and workspace data.

Prerequisites: **Python 3.11–3.13, Node.js 20+, npm, and Git**. Git is used only to apply a trusted fixture remedy, not to execute submitted repositories.

### macOS / Linux

```bash
cp .env.example .env
# Edit .env to configure your own provider keys and a workspace password.
bash scripts/run.sh
```

Open **http://localhost:8000**. The production UI and API share one origin.

### Windows PowerShell

```powershell
Copy-Item .env.example .env
# Edit .env, then:
powershell -ExecutionPolicy Bypass -File scripts/run.ps1
```

### Docker

```bash
cp .env.example .env
# Configure .env before exposing the service.
docker compose up --build
```

The named volume preserves the database and signing key. Docker configuration is provided but was **not executed in the build workspace**, where Docker was unavailable.

### Manual setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd web
npm ci
npm run build
cd ..
PYTHONPATH=backend python -m uvicorn guardian.main:app --host 0.0.0.0 --port 8000
```

**Keep one server worker for this release.** Runtime credentials, request budgets, and per-document synchronization locks are process-local. SQLite records and session signing state are durable.

## Fastest working demo

1. Open **Review studio**. A fresh session starts with no incidents; no story is silently preloaded.
2. Select **Worker scaling**. Click **Review change** before teaching anything: the generic detector identifies a capacity change but cannot invent a historical constraint.
3. Click **Load demo experiences**. All supplied incidents are explicitly synthetic fixtures.
4. Click **Compare memory**. The same input and deterministic reviewer run with memory off and on; AI narratives are disabled in both arms.
5. Inspect the memory-informed review. See the changed file/line, applicable incident, recorded worker limit, and fixes that previously failed.
6. Open **Regression check → Run controlled check**. The fixed trusted test runs, the patch is checked/applied by Git, and the test runs again. It verifies a configuration policy—not actual GPU safety.
7. Try **Docs only**: no unrelated incident should influence the result. In the Learning lab, also try **Workers within the learned limit**.
8. Record a failed remedy. It becomes human-reported experience and is recalled on a later applicable review.

Without credentials, this is explicitly a **local SQLite memory demo**, not proof of Hindsight usage. To demonstrate the hackathon integration, complete the next section.

## Connect Hindsight and Groq

Use `.env` on your own machine or your host's secret manager:

```dotenv
GUARDIAN_PASSWORD=choose-a-long-random-workspace-password
HINDSIGHT_API_URL=https://api.hindsight.vectorize.io
HINDSIGHT_API_KEY=your-key
HINDSIGHT_BANK_ID=orvin-guardian
GROQ_API_KEY=your-key
GROQ_MODEL=openai/gpt-oss-120b
```

The model is configurable; availability depends on your Groq account. The UI's **Connections** dialog can alternatively hold keys in server memory for the current workspace. It never saves those keys in browser localStorage or SQLite. Only enter credentials on a server you trust.

1. Save configuration and test the saved connections.
2. Load/teach an incident. With Hindsight configured, retention is attempted after local persistence.
3. Expand the incident in **Memory library**. Use **Sync to Hindsight** if necessary.
4. **Accepted** means the API acknowledged an asynchronous retention operation; it does **not** mean the document is queryable yet.
5. Click **Verify cloud recall** after processing. Only a real recall tied to this document earns **Hindsight recall confirmed**.
6. Run a relevant review with memory enabled. It calls Hindsight recall with strict service/environment tags. Only document-linked applicable lessons influence the policy. With AI explanation enabled, it requests Hindsight reflection and, separately, a Groq explanation.
7. Inspect **Memory trail** and **Evidence JSON** for actual fact IDs, bank ID, provider responses/status, and the local original incident evidence.

**Failure behavior:** a configured but failing Hindsight connection never silently becomes successful local memory. The review continues with generic current-code findings and an explicit cloud-memory error. Groq failures never invent an explanation or test result.

The initial build used mocked HTTP contracts. Subsequent participant-authorized live verification reproduced and fixed a nullable-field recall crash, confirmed the existing cloud incident can be linked, and passed **14 live integration checks** in an isolated synthetic test bank. Real Hindsight retain/recall/reflect and Groq explanation/drafting succeeded. The tested Groq model is `openai/gpt-oss-120b`; availability is account-specific. See `LIVE_VERIFICATION.md` and `artifacts/live-verification/full-verification.json`. Recheck your own local installation and use fresh private credentials.

## What is implemented

| Capability | Behavior |
|---|---|
| Changed-code analysis | Strict unified-diff parsing; added-line evidence for worker configuration, destructive SQL, major dependencies, broad permissions, credential patterns, and timeout changes |
| Persistent experience | Original incident evidence, outcomes, reviews, activity, and session state in SQLite |
| Hindsight memory | Real REST retain, strictly tagged recall, document-linked provenance, recall confirmation, and reflection |
| Groq reasoning | Structured evidence-bound explanations; separate status and errors; no policy override by model output |
| Failed-fix memory | Failed human-reported remedies are saved and surfaced on applicable future changes |
| Applicability | Service + environment + supported change category; unverified, retired, superseded, and irrelevant lessons are excluded |
| Supersession | Replace a lesson within the same scope while retaining the historical record; old cloud documents can be resynced |
| Proof of learning | Identical input hash, detectors, and policy with memory off/on; zero effect is shown honestly |
| Regression learning | Incident-backed worker bound generates a minimal fixture patch; `git apply --check`, actual application, before/after fixed Python check |
| Teach-the-agent | Structured incident form; save locally first; truthful asynchronous cloud retention status |
| Draft from logs | Groq-assisted, secret-redacted, unverified incident draft requiring human review; no automatic save or invented worker bound |
| Why not used | Explicit rejection reasons for each considered local incident |
| Public PR import | Read-only public GitHub PR import, captured head SHA, omitted-context warning; no GitHub write token |
| Feedback and audit | Separate acceptance/outcome states, inspectable evidence JSON, export, and real activity timeline |
| Workspace isolation | Signed expiring sessions; per-workspace local queries and separate Hindsight banks; optional deployment password |
| Interface | Responsive review studio, memory library, learning lab, activity, provider configuration, evidence/patch export |

## How the memory loop works

```text
Human-approved incident / human-reported remedy outcome
        │
        ├── SQLite original evidence ledger (durable, workspace-scoped)
        └── Hindsight retain (stable document ID, strict scope tags)
                         │
New diff → parse and detect changed-code evidence
                         │
             Hindsight recall + source linkage
                         │
      service/environment/status/category applicability gate
                         │
   evidence-backed policy + failed fixes + Hindsight reflection
                         │
      optional Groq explanation → human review → outcome
```

Hindsight stores/extracts experience rather than replacing the original evidence ledger. The ledger preserves full originals and explicit constraints; Hindsight recall controls which cloud-linked lessons are considered. A fresh browser page can reuse persisted experience, but model weights are not trained.

## Transparent priority policy

The displayed number is a **heuristic priority index**, not an outage probability, measured accuracy, financial estimate, or real blast radius.

- Worker changes: 34 base points when increasing/unknown prior value; +10 for at least a threefold increase; decreasing changes receive 12.
- Destructive database statements and broad permissions have stronger intrinsic detector weights.
- Aggregate base index: strongest detector weight plus a bounded contribution from other findings.
- A matching, documented worker-bound violation adds 35; an already-satisfied bound can reduce a concurrency-only review by 18. Other applicable lessons add bounded context priority. These are explicit policy constants, not learned model parameters.
- Index ≥70: hold for remediation; ≥30: human review; otherwise: no supported blocker found. Incomplete low-risk PR context is **needs_context**, never a pass.

The seeded worker example derives **44 → 79** from its actual diff and recorded four-worker constraint. Documentation-only input derives zero and uses no incident. If memory is absent, irrelevant, unverified, or unavailable, there is no invented memory contribution. Conflicting independent constraints are not fully resolved by this release; use supersession and human judgment.

## Testing

```bash
pip install -r requirements-dev.txt
PYTHONPATH=backend python -m pytest -q
cd web && npm ci && npm run build
```

Optional browser smoke suite (start the app first):

```bash
pip install playwright==1.51.0
python -m playwright install chromium
# Linux may require Chromium OS dependencies.
python scripts/browser_smoke.py
```

See [validation report](docs/VALIDATION.md), [architecture](docs/ARCHITECTURE.md), and [security boundaries](docs/SECURITY.md). Screenshots and recorded test outputs are in `artifacts/`.

## Deploy and present

- [Local / screen-share / persistent public hosting instructions](docs/DEPLOYMENT.md)
- [Live demo script and recovery plan](docs/DEMO.md)
- [Hackathon submission checklist and editable article draft](docs/SUBMISSION.md)
- [Configuration variables](.env.example)

A Render Docker blueprint and Docker Compose configuration are included. A permanent hosted deployment requires your repository/hosting account and secrets; it has **not** been published on your behalf. Use the current Arena live preview for this session, not as a permanence guarantee.

## Deliberate boundaries

This is a bounded hackathon release, not an autonomous production merger or a complete SAST platform. It does not execute user repositories, automatically apply PR patches, open PRs, infer real capacity from GPU measurements, support private PRs, or guarantee production correctness. Secret redaction is pattern-based and incomplete. Review sensitive inputs before sending them to providers.

Accounts use expiring browser-held workspace tokens, not a production identity provider. Losing the token loses convenient access to that workspace. The local ledger has no import/recovery UI. Keep the browser profile for a live demo, back up the data directory, and export the workspace before switching sessions.

Original application source is provided under [MIT](LICENSE). Third-party dependencies retain their own licenses; see [notices](THIRD_PARTY_NOTICES.md).
