# Live verification and recall hotfix

## Result: 14 live core-integration checks passed

The participant authorized a bounded test using their provider credentials. Credentials were kept out of source files and reports. One new isolated Hindsight bank with one clearly synthetic incident was created. The participant's existing bank was queried read-only; its memories were not modified.

## Confirmed root cause

A real Hindsight recall response included observations where `context`, `document_id`, and `metadata` were `null`. These are legal optional fields. The original application attempted to concatenate a null context with a string while mapping facts, causing:

```
TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'
```

That application defect produced the generic error banner. Waiting for processing or replacing a valid key would not fix it. The parser is now null-safe, source-fact handling is defensive, and unlinked observations do not become fabricated source confirmation. Six additional regression tests cover these cases and model availability.

A second issue was identified: the participant's Groq model listing did not include the old default `llama-3.3-70b-versatile`. The account did list `openai/gpt-oss-120b`; actual structured explanation and draft requests succeeded with that model. The default is updated, the Connections field reflects configured state, and connection testing now checks the selected model against the returned model list rather than authenticating credentials alone.

## Executed live checks

| Check | Observed result |
|---|---|
| Both provider credentials and selected model | Accepted; selected model available |
| Existing bank recall with fixed parser | Seven facts processed, one document linked, no existing-memory write |
| Hindsight retain in isolated test bank | Accepted |
| Hindsight document-linked recall | Confirmed on the second bounded verification attempt |
| Same-input memory comparison | 44 without memory → 79 with Hindsight-linked memory |
| Failed-remedy memory | Two unsuccessful fixture remedies surfaced |
| Hindsight reflection | Completed with source evidence returned |
| Groq explanation | Valid structured response from `openai/gpt-oss-120b` |
| Trusted regression fixture | Baseline exit 1; Git patch applied; patched exit 0 |
| Documentation negative control | Index 0; zero incident matches |
| Wrong-service scope | Zero applied incidents and zero memory contribution |
| Already-mitigated change | Index 34 → 16; recorded worker bound recognized as satisfied |
| Groq incident draft | Unverified; no invented worker bound; not automatically saved |
| SQLite reopen | Incident and review remained available |

The main live flow used 13 external API requests, in addition to the small initial authentication/model diagnostic. Source details, actual fact IDs, request paths, and test-bank ID are in `artifacts/live-verification/full-verification.json`. No keys, session tokens, or raw private memory text are included.

## Local checks

- **37 backend tests passed**, including six newly added recall/model regression tests.
- TypeScript check and Vite production build passed.
- Desktop/mobile browser smoke checks are separately recorded in `artifacts/browser-smoke.json`.

## Complete combined package

**`orvin-guardian-complete.zip` already contains the repaired backend and rebuilt web interface. Do not apply a separate hotfix to this complete package.**

For an existing installation, follow `UPGRADE_FROM_OLDER_COPY.md`: stop the old server, preserve `.env` and the whole `data/` folder, and ensure `GROQ_MODEL=openai/gpt-oss-120b` in the private configuration. Start the combined project, hard-refresh the browser, test saved connections, then click **Verify cloud recall** on the already-uploaded incident. A second upload is not needed merely to repair parsing.

The earlier small `orvin-guardian-recall-fix.zip` remains an optional repair method for people keeping an old source tree. It is not required for this merged archive.

## Boundaries and security

This is not a production certification, GPU capacity benchmark, full repository audit, permanent external deployment, or verification of Band desktop use. The participant's own Windows copy cannot be patched remotely by editing this workspace; it must receive the fix locally.

The shared credentials should now be revoked and replaced. Store replacements privately in `.env` or your hosting secret manager. Do not paste new keys into chat. The new synthetic verification bank can be deleted from the participant's Hindsight account after evidence is no longer needed; do not delete their original demonstration bank.


## v2.1 repository-comparison upgrade

The full `orvin-guardian-demo-upgrade.zip` includes this repair and preserves the previously verified provider implementation. The new release UI/reports/CI client/detectors were regression- and browser-tested locally; no real-provider calls were repeated for the merge. Use `DEMO_UPGRADE.md` to preserve your local configuration and data, then verify the upgraded participant installation separately.
