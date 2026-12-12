# ORVIN Guardian — pre-merge review

## CI preflight review

| Signal | Observed result |
|---|---|
| Suggested CI disposition | **HOLD** (exit 1) |
| Priority index | 79 / 100 — not an outage probability |
| Scope | atlas-inference / production |
| Memory source | local |
| Applicable lessons | 1 |
| Review ID | run-08156f85-ca74-4c12-93b2-9dc39906c14e |
| Input SHA256 | 25224cf773e8a2762d3e9ef4d43df26e64e8afcdc7f55a443230862b6c3becd0 |

The current change violates a recorded service-specific constraint. 1 applicable incident(s) explain why this needs attention.

## Change-intelligence factors

| Lens | Findings | Peak detector weight |
|---|---:|---:|
| Capacity & workers | 1 | 44 |
| Dependency compatibility | 0 | 0 |
| Secrets & configuration | 0 | 0 |
| Database changes | 0 | 0 |
| Container & access | 0 | 0 |
| Timeout behavior | 0 | 0 |

> Weights are non-additive review signals, not measured blast radius.

## Findings

### Worker capacity boundary changed
Location: deploy/inference.json:3
Worker concurrency changes from 2 to 8. Deployment capacity must be established; this is not an OOM prediction.

```
  "worker_concurrency": 8,
```

## Memory provenance and unsuccessful fixes

### Atlas workers exhausted the shared GPU budget
- Source incident: inc-3103eb95-b493-49a3-9e5a-636c23575712
- Applicability: Same service, environment and detected change category. Current 8 workers exceed recorded bound 4.
- Evidence label: synthetic demonstration fixture
- Prevention: For atlas-inference production on the shared-gpu deployment, require worker_concurrency &lt;= 4. Re-evaluate after any hardware or model change.
- Actual recalled fact IDs: none in this review
- Previously unsuccessful remedy: Restarting all workers reproduced the failure.
- Previously unsuccessful remedy: Increasing request timeouts did not address capacity.

## Check evidence

No regression check was run for this review. No verified-patch claim is made.

## Provider observations

- recall: local_only
- reflection: not_requested
- groq: not_requested

## Limits

Focused deterministic review only. No remote merge is blocked and no production safety is certified.
Cloud configuration is not proof of recall. Synthetic incidents are demonstrations, not real outage history.
This report does not post a PR comment, install a branch-protection rule, or apply changes to a repository.
