# ORVIN Guardian — start here

## Demo upgrade

For `orvin-guardian-demo-upgrade.zip`, start with `DEMO_UPGRADE.md`. It is the full merged application, with prebuilt assets; no older ZIP or separate patch is required.

## Open the application

Use the **ORVIN Guardian Live Preview** in this conversation. It is already running. Your browser gets its own isolated workspace; the test runner's incidents are not shared into it.

## Download and run your own copy

The `orvin-guardian-complete.zip` is the complete merged project: full source, prebuilt web interface, tests, live verification evidence, deployment files, and guides. **The Hindsight recall fix and Groq model update are already included; no separate patch is needed.**

**Upgrading an existing installation? Read `UPGRADE_FROM_OLDER_COPY.md` first so you preserve your `.env`, entire `data/` folder, and workspace access.**

1. Extract the archive.
2. Install Python 3.11–3.13, Node.js 20+, and Git if needed.
3. Copy `.env.example` to `.env` and configure your own keys. Set `GUARDIAN_PASSWORD` before exposing a keyed server publicly.
4. Run **`bash scripts/run.sh`** (macOS/Linux) or **`powershell -ExecutionPolicy Bypass -File scripts/run.ps1`** (Windows).
5. Open **http://localhost:8000**.

## Three-minute product tour

**Review studio → Load demo experiences → Worker scaling → Compare memory → Inspect full review → Regression check → Run controlled check.**

Then try **Docs only** and **Workers within the learned limit** in Learning lab. Record a failed remedy and review again. Teach a new scoped incident, or use Groq's unverified draft-from-logs.

## Connect the real cloud loop

In **Connections**, save and test credentials. In **Memory library**, expand a lesson, **Sync to Hindsight**, then **Verify cloud recall** after processing. Run a relevant review with memory and AI enabled; inspect the **Memory trail** for actual fact IDs and reflection.

**Live verification update:** 14 authorized synthetic integration checks now pass, including real Hindsight retain/recall/reflect and Groq explanation/drafting. The nullable recall-field crash was fixed. Use `openai/gpt-oss-120b` or another model actually available to your account. See `LIVE_VERIFICATION.md`. Local SQLite mode remains explicitly labeled and is not a substitute for cloud proof.

## Included evidence

- **73 passing backend tests**, production TypeScript/web build.
- Browser workflow checked on desktop and 390px mobile; no page JavaScript errors in that run.
- Real trusted fixture: failing baseline, Git-applied remedy, passing rerun.
- Dependency advisory scans with no known advisories reported at scan time.

See `docs/VALIDATION.md` for precise boundaries. A fixture check is not production verification.

## Your handoff map

| Need | File |
|---|---|
| Full setup and feature explanation | `README.md` |
| Permanent public hosting / screen sharing | `docs/DEPLOYMENT.md` |
| Judge demo script | `docs/DEMO.md` |
| Solo submission checklist + editable article/post | `docs/SUBMISSION.md` |
| Architecture / security / limitations | `docs/ARCHITECTURE.md`, `docs/SECURITY.md` |
| Test results and screenshots | `artifacts/` |
| Container / hosting configuration | `Dockerfile`, `compose.yaml`, `render.yaml` |

Your permanent repository/host, keys, demo video, article/social publication, and organizer submission still need your action. No external account deployment has been claimed.
