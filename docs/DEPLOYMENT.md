# Run locally, screen-share, or host publicly

## 1. Local / in-person demo

Run `bash scripts/run.sh` (or `scripts/run.ps1` on Windows) from the extracted project. Open http://localhost:8000. The first launch installs the small Python stack and compiles the web app if a production bundle is not already present.

Prepare `.env` with Hindsight and Groq credentials before launch. Use the **Connections** dialog to confirm authenticated connectivity; then sync and verify individual lessons. Environment keys remain server-side. Browser-entered keys last only until the server restarts.

Keep this same browser profile throughout the demo. The browser stores a seven-day workspace bearer token; the database and signing key in `data/` survive app restarts. A fresh incognito window intentionally starts a separate empty workspace. Nothing is shared across attendees by default.

## 2. Online screen-sharing

Use the same local setup. Share the browser window, not your editor's `.env` or terminal secrets. Before the call:

- Test the review, compare, and regression-check flow once.
- Confirm Hindsight facts are queryable; asynchronous retention is not immediate.
- Capture a short screen recording as a fallback, clearly identified as prerecorded if used.
- Disable disruptive notifications. Increase browser zoom if the audience needs larger text.
- Export workspace evidence to JSON, which excludes API credentials and session tokens.

No tunnel is needed when judges only watch your screen. If they must interact independently, deploy a persistent host instead; they will receive isolated new workspaces.

## 3. Public persistent deployment

The repository includes `Dockerfile`, `compose.yaml`, and a Render `render.yaml` blueprint. They have not been published to an account or container-runtime tested here.

### Push your own repository

Extract the ZIP, open its project folder, and use your own repository URL:

```bash
git init
git add .
git commit -m "Build ORVIN Guardian engineering memory agent"
git branch -M main
git remote add origin https://github.com/YOUR_ACCOUNT/YOUR_REPOSITORY.git
git push -u origin main
```

Never commit `.env`, `data/`, `.session-key`, provider credentials, or a browser token. Existing `.gitignore` excludes them. Dependency license notices must remain.

### Render blueprint

1. In your own Render account, create a Blueprint from your repository and inspect `render.yaml` before confirming resources.
2. Use a Docker web service with a **persistent disk mounted at `/app/data`**. The supplied blueprint requests a disk-capable service plan; persistent disks may require paid resources. Check your account's current offerings before purchase.
3. Supply `GUARDIAN_PASSWORD`, `HINDSIGHT_API_KEY`, and `GROQ_API_KEY` through the host's secret settings. Never put their values in YAML.
4. The image binds to `0.0.0.0` and honors `PORT`. Health path: `/health`.
5. Keep **one instance/worker**. Mount storage and preserve the signing key together with SQLite.
6. Wait for a successful deployment/health check, open the host-provided HTTPS URL, authenticate, and test the real provider loop there.
7. Seed/teach experiences in the hosted workspace. Your local browser workspace is not automatically copied to a different origin; there is no import UI in this release.

If using another container host, deploy the same image, expose its configured port over HTTPS, mount durable storage at `/app/data`, and supply the same secrets. A static-only host is insufficient because this application needs Python, SQLite, provider secrets, and the API.

### Public-demo safeguards

Set a strong deployment password **before** enabling paid server-wide provider keys. Application workspaces are isolated, but a publicly open demo can still consume shared provider credits. Use low-budget disposable demo credentials and the host's request/usage controls.

### Arena live preview

The running app is available in this conversation's **Live Preview**. It is a session preview, not an independently provisioned permanent deployment. The downloadable source is the durable handoff. Rebuild `web/dist` if preview assets are absent after restoring a workspace snapshot.

## Troubleshooting

| Symptom | Action |
|---|---|
| UI asks you to build web assets | `cd web && npm ci && npm run build`, then restart Python |
| Hindsight says accepted, not confirmed | Wait for ingestion; use Verify cloud recall. Do not relabel acceptance as recall success |
| Cloud configured but zero applicable memories | Inspect facts, bank, tags, document linkage, status and scope; do not force unrelated incidents |
| Hindsight/Groq HTTP error | Test keys/quota/base URL or Groq model; provider errors stay explicit |
| Regression runner refuses input | Use the exact Worker scaling or already-mitigated fixture with an applicable lesson containing max_workers |
| Git patch does not apply | Ensure Git is installed; arbitrary user patches are intentionally not supported |
| Browser restarts to an empty workspace | Use the original profile/origin/token. A different origin or new session is isolated by design |
| Records disappear after redeploy | Check persistent disk mount and `GUARDIAN_DATA_DIR`; ephemeral filesystem is not durable storage |
| Port already occupied | Set `PORT=8001` for the run script; Vite development proxy must match backend port if changed |
| Wrong password or expired token | Reconnect. There is no enterprise account recovery system in this release |
