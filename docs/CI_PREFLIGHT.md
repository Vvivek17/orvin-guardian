# Portable PR reports and CI preflight

## From the interface

Run/open a review in Review studio, then click **Export PR report**. The Release desk can export its latest persisted review too. The authenticated endpoint is `GET /api/reviews/{review_id}/report`. Old saved reviews remain exportable without a database migration.

The Markdown includes input hash, imported head SHA when available, actual factor counts, source-linked incident facts, unsuccessful fixes, provider observations and real check outputs (or an explicit statement that no check ran). It is a proposed review report, not an automatically posted GitHub comment or a production safety attestation.

## Command-line client

`scripts/preflight.py` uses only Python's standard library and calls an already-running trusted Guardian server. It does **not** clone, import or execute the reviewed repository or apply a patch.

1. Use a password-protected HTTPS Guardian server for remote use. Keep a single backend worker as documented.
2. Use the bearer token of your **existing** workspace; a new workspace has a different memory bank and does not inherit the demo incidents. Sessions expire after seven days. Obtain the token privately from your own browser's Application/Local Storage under `orvin.guardian.session.v2`, or manage a dedicated session through the documented authentication API. Treat this token as a secret; never paste it into chat, screenshots or a public workflow file.
3. Supply `GUARDIAN_SERVER_URL` and `GUARDIAN_SESSION_TOKEN` as private environment variables (CI: repository/environment secrets).
4. Create a complete unified diff and run:

   ```powershell
   python scripts/preflight.py --diff change.diff --service atlas-inference --environment production --title "Pre-merge review" --output guardian-preflight
   ```

The environment variables must already be set privately. This command does not need your Hindsight/Groq keys: those remain on the Guardian server. `--ai` optionally requests advisory narratives; default CI comparisons do not require Groq. Never put a token inside `--server` or commit a token-setting command. Plain HTTP is allowed only for loopback; redirects are refused to prevent forwarding bearer credentials.

### Exit codes

| Code | Meaning |
|---:|---|
| 0 | The focused review policy returned pass with no omitted-context/recall-failure override. This does not establish general code safety. |
| 1 | Hold/remediate under the current review policy. |
| 2 | Human review/context needed, configured recall failure, client/server error, absent/expired token, or an incompatible server contract. |

When the request completes, JSON and Markdown evidence files are written using the output prefix. A report-download failure is also nonzero. Known binary, submodule, combined-diff and file-block omission markers set incomplete context; `--context-incomplete` is available when you know context is missing. Unknown omissions cannot be inferred from absent information. The client never converts a server/network error into a clean pass. Local SQLite memory is labeled local; it must not be presented as live cloud recall.

## Optional manual workflow template

`examples/github-actions/guardian-preflight.yml` is **not enabled automatically**. To use it, review it, place it under `.github/workflows/`, set the Guardian server URL/session token secrets, and run it manually with a PR number. It checks out the trusted default branch, fetches PR changes only as text, and runs the trusted client. It does not checkout/execute PR code. The PR input is validated as numeric. Artifact uploads may contain source-code evidence, so follow your repository's access/retention policy.

This template does not post comments or add branch protection. Do not claim a branch is protected merely because a report says HOLD. A production integration needs a stable service identity, GitHub App installation scoping, signed events, durable jobs, idempotency, quotas, policy decisions for forks/provider outages, and explicit required-check configuration. None of those external account changes was performed here.
