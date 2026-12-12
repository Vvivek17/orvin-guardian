# Demo-window upgrade: full project, no patch required

This archive is the complete updated ORVIN Guardian. Your prior working ZIP remains a fallback. No source/dependency transplant from the friend's repository is required to run it.

## What changed

- New **Release desk** with an observed-state walkthrough, scenario catalog and scoped policy inventory.
- Six change-intelligence lenses and authenticated **Export PR report** downloads.
- New secret-reference, Pydantic migration, column-drop, and root-container scenarios.
- More careful dependency applicability and executable-file handling.
- Standard-library CI client, evidence exports and optional manual workflow template.

The original review/memory/learning lab/activity/feedback/cloud/regression features remain intact. No new runtime dependency was added. The interface is already built.

## Windows: keep the working installation safe

1. Stop the old server with **Ctrl+C** before copying database files. Keep its project folder and original ZIP.
2. Extract `orvin-guardian-demo-upgrade.zip` into a **new** folder. Open the inner `orvin-guardian` folder in VS Code.
3. From the copy you are currently running, copy your private `.env` and **entire `data` folder**, including `.session-key`, into the new inner project folder. If `GUARDIAN_DATA_DIR` is custom, preserve that actual directory/path instead. Do not copy `.venv` or `node_modules`.
4. In `.env`, retain your bank setting and ensure `GROQ_MODEL=openai/gpt-oss-120b`. Use your privately rotated credentials. Never put keys into screenshots, chat, or the repository.
5. From the NEW project's PowerShell terminal:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File ".\scripts\run.ps1"
   ```

6. Open **http://localhost:8000** in the **same browser profile** as before. Press **Ctrl+F5**. Do not clear site data, sign out, use incognito, or change the hostname if preserving your existing workspace token.
7. Open **Connections → Test saved connections**, then verify your existing incident in **Memory library → Verify cloud recall**. No re-upload is needed solely for this upgrade.

The ZIP intentionally contains no private local data or credentials. Our tests ran in the assistant's Linux workspace, not on your Windows computer. If anything fails minutes before judging, stop the new server and restart the preserved old project using its unchanged data/configuration. Do not delete or seed over records while diagnosing an unexpected empty workspace.

## Short demo order

1. **Release desk**: explain incident → evidence → guard → future lesson.
2. **Memory library**: show an existing lesson, unsuccessful remedies, and actual cloud confirmation/fact evidence.
3. **Learning lab → Scale inference workers → Run comparison**: identical input, honest observed difference.
4. Memory-informed **Inspect full review → Memory trail → Regression check → Run controlled check**.
5. **Export PR report**: inspect the Markdown evidence. Nothing is automatically posted to a repository.
6. Show **Harmless Redis documentation** or **Workers within the learned limit** as a negative/mitigated control.
7. If time remains, use Release desk's new secret-reference scenario: it requests deployment evidence rather than pretending the production secret was proven absent.

All examples are synthetic. The regression check is an actual configuration-policy fixture, not a GPU benchmark or production-safety certification. Comparison state on the Release desk is current-tab state; saved reviews/activity persist, but the current-tab comparison is reset by a browser reload.

## Read the honest comparison

`docs/REPOSITORY_COMPARISON.md` contains the feature matrix, pinned source references, reproduced bugs, strengths of both projects, exact adopted features, deferred work, and audit limitations.

Do not claim the separate AutoML/training platform, arbitrary AI patch verification, live self-healing infrastructure, automatic GitHub merge protection, or Band desktop completion has been added by this upgrade.
