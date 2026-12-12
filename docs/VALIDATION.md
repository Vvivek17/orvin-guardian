# Validation report

This report distinguishes executed checks from configuration and mocked-provider coverage. It is not a production certification.

## Executed successfully

| Check | Result | Evidence |
|---|---|---|
| Backend regression suite | **73 passed** | `artifacts/pytest.txt` |
| TypeScript type check | Passed (`tsc --noEmit`) | `npm run build` |
| Production web bundle | Passed with Vite 6.4.6 | `artifacts/web-build.txt` |
| Live local health/static routes | HTTP 200 | Running FastAPI preview and release smoke |
| Chromium desktop/mobile smoke | **8 workflow checks passed**, zero page JavaScript errors | `artifacts/browser-smoke.json` and screenshots |
| Real trusted configuration check | Baseline exit 1, Git patch applied, rerun exit 0 | Backend test and browser regression-check screenshot |
| Already-mitigated fixture | Before/after checks both exit 0 | Backend regression suite |
| Persistence reopen | Incidents/reviews and the original signed session survived database/app reopening | Backend suite |
| npm dependency advisory scan | Zero reported advisories across the resolved dependency tree at scan time | `artifacts/npm-audit.json` |
| Python runtime requirement advisory scan | No known vulnerabilities reported in resolved requirements at scan time | `artifacts/python-audit.json` |

Initial dependency advisory findings were repaired by updating Vite, FastAPI/Starlette, and python-dotenv; final scans were rerun. A clean advisory scan does not establish absence of all vulnerabilities or security issues.

## Backend coverage

- Health, invalid/missing/tampered/expired auth, configured-password enforcement, cross-workspace isolation.
- Empty bank and no fabricated memory; scenario id overrides rejected; submitted worker values respected.
- Same-input memory ablation, scoped historical constraint, failed remedy recall, docs negative control, unrelated services/environments, already-mitigated changes.
- Intrinsic destructive migration risk, major dependency upgrade evidence, malformed/empty/truncated diff rejection, unknown fields/enums, request-size and rate limits.
- Trusted fixture allowlisting, actual patch application/checks, and rejection of stale retired lessons for later validation.
- Durable incident/review/session persistence; retirement and scope-checked supersession.
- Separate human acceptance and outcome states; unverified unknown outcomes; human-reported failed remedies becoming later experience.
- Provider-not-configured states; Hindsight HTTP errors remain errors, with no silent local substitution.
- Mocked retain payload, async acceptance vs recall confirmation, official results/text shape, document linkage, strict tags, reflect and Groq structured response handling.
- Successful but empty Hindsight recall produces no invented match.
- Log drafting requires Groq, remains unverified, invents no worker bound, and does not retain automatically.
- Pattern redaction of incident bodies, quoted credentials, review titles/diffs, external draft input, and exports.

## Browser workflow exercised

1. Clean isolated workspace loads.
2. Explicit demo seeding updates scope candidates.
3. Memory-informed review renders the actual derived finding and index.
4. Regression check displays real before-fail / after-pass output.
5. Fair comparison displays both real policy results.
6. Library exposes local-only provenance and disables unavailable cloud actions.
7. Page reload preserves the workspace and incidents.
8. 390-pixel mobile navigation works without page-level horizontal overflow.

## Live verification update and remaining responsibilities

- Initial provider validation was mocked. **Update: real Hindsight retain/recall/reflect and Groq explanation/draft now pass 14 authorized synthetic integration checks**, recorded in `LIVE_VERIFICATION.md`. The original nullable-field crash was reproduced against the live response and repaired. Your own Windows installation must still receive the hotfix and be rechecked.
- A permanent external deployment: requires your repository, account, resources, and secrets.
- Docker build/run, Windows PowerShell execution, macOS execution, reverse-proxy/host-specific behavior, private GitHub PR import, real GPU capacity, full repository tests, production SSO/RBAC, load testing, penetration testing, and end-to-end secret detection.
- Actual event video/article/social publication or judging submission.

Runtime used for local validation is recorded in `artifacts/environment.json` (Python 3.13, Node 20, Linux). The test suite emits one **test-client deprecation warning** about HTTPX compatibility; it does not fail. The Dockerfile targets Python 3.12 and is provided without a claim of container-runtime verification.

## Reproduce

```bash
pip install -r requirements-dev.txt
PYTHONPATH=backend python -m pytest -q
cd web && npm ci && npm run build
# In another terminal, start the app, then:
python scripts/browser_smoke.py
```

The optional browser suite requires Playwright and Chromium dependencies. To rerun advisory scans, install `pip-audit`, run `python -m pip_audit -r requirements.txt`, and run `npm audit` in `web/`.


## Time-boxed repository integration (v2.1)

The current suite includes the original regressions and new detector, package-scope, report authorization, legacy-record, CI exit-code and credential-redirect checks. The browser script now covers 12 desktop/mobile flows, including Release desk and Markdown download. Friend-core adversarial reproductions and lockfile audit are under `artifacts/repository-audit/`; methodology and limitations are in `docs/REPOSITORY_COMPARISON.md`. The earlier 14-check live report is historical and was not rerun with real credentials for this merge. New CI/report/UI behavior was tested locally, not on Windows or a hosted CI account.
