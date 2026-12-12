# Upgrade to the complete combined project without losing your workspace

**For the newer `orvin-guardian-demo-upgrade.zip`, follow `DEMO_UPGRADE.md`. The same private-data/session preservation rules below apply.**

The complete archive contains all application source and previously implemented features, with the recall parser/model fixes already merged. No separate repair ZIP or repair command is needed.

Your own API keys, database, and browser session are private runtime state, not distributable source. They are intentionally not included in the download. Preserve them from your existing local installation as follows.

## If you already ran the old copy on Windows

1. In the old app's VS Code terminal, press **Ctrl+C** and wait for the server to stop. Do this BEFORE copying its database.
2. Keep the old project folder as a backup. Do not delete it.
3. Extract `orvin-guardian-complete.zip` into a NEW folder.
4. From your OLD project folder, copy these two items into the NEW extracted `orvin-guardian` folder (the folder containing `README.md`, `backend`, `web`, and `scripts`):
   - Your `.env` file.
   - The ENTIRE `data` folder, including `.session-key` and any SQLite-related files. Do not copy only the database file.
5. If you configured `GUARDIAN_DATA_DIR` to an absolute or custom path, preserve that actual data directory instead; do not accidentally switch to an empty database.
6. Open the NEW project folder in VS Code using **File → Open Folder**.
7. Open its `.env` privately and ensure this line is set:

   ```dotenv
   GROQ_MODEL=openai/gpt-oss-120b
   ```

   An old value copied from the previous `.env` overrides the new application's default, so check this explicitly.
8. Revoke the credentials previously shared in chat and put their fresh replacements in `.env`. Do not send replacements to chat or commit them. Save with **Ctrl+S**.
9. Start from the NEW project's PowerShell terminal:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File ".\scripts\run.ps1"
   ```

10. Use the SAME browser profile and the SAME URL as before (normally `http://localhost:8000`). Press **Ctrl+F5** to refresh web assets without clearing localStorage. Do not sign out, clear site data, switch to incognito, or change `localhost` to `127.0.0.1` if you want to retain the existing browser workspace token.
11. Open **Connections → Test saved connections**. Then open the existing Atlas incident in **Memory library → Verify cloud recall**.

With the original full data directory and browser token preserved, the same workspace and its Hindsight bank mapping remain usable. If a new empty workspace appears, stop and check the data path/origin/profile before seeding or deleting anything. There is no recovery/import UI in this release.

## If this is your first installation

You do not need any older ZIP or patch. Follow `START_HERE.md`: copy `.env.example` to `.env`, configure your own private keys, and use the appropriate startup script.

## What the complete ZIP includes

- Full FastAPI backend and React/TypeScript frontend source.
- Prebuilt production web assets; npm lockfile and Python requirement files for rebuilding.
- Hindsight retain/recall/reflect; null-safe fact parsing and strict source/applicability handling.
- Groq explanations and unverified incident drafts; account-aware model checks.
- Persistent scoped workspaces, incidents, reviews, outcomes, failed-remedy memory, retirement and supersession.
- Same-input memory comparison, evidence-linked review cards, rejection reasons, and trusted regression checks/patch export.
- Public GitHub PR import, activity log, workspace export, and responsive UI.
- Tests, 14-check live integration report, screenshots, setup/demo/security guides, CI, Docker/Compose, and hosting configuration.

## Intentionally excluded

Actual `.env` secrets, any participant's private runtime data or signing key, virtual environments, `node_modules`, caches, and Git credentials/history. Their exclusion does not remove application features or source. Requirements and lockfiles restore dependencies; the startup script creates a fresh virtual environment in the new folder.
