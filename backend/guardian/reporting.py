"""Inspectable release signals and portable reports, derived from real review records."""
import re
from .security import redact, redact_object

LENSES = [
    ('concurrency', 'Capacity & workers'), ('dependency', 'Dependency compatibility'),
    ('secret_drift', 'Secrets & configuration'), ('migration', 'Database changes'),
    ('permissions', 'Container & access'), ('timeout', 'Timeout behavior'),
]


def release_gate(run):
    """A bounded CI disposition, not a merge operation or production-safety verdict."""
    reasons = []
    if run.get('decision') == 'block':
        status, code = 'hold', 1
        reasons.append('The current review policy requires remediation.')
    else:
        if run.get('decision') != 'pass':
            reasons.append('The review needs human attention or additional context.')
        if run.get('context_incomplete'):
            reasons.append('Some pull-request context was omitted.')
        if run.get('memory_enabled') and run.get('memory_source') == 'unavailable':
            reasons.append('Configured incident recall failed; a missing result is not a clean check.')
        status, code = ('needs_review', 2) if reasons else ('pass', 0)
    return {'status': status, 'exit_code': code, 'reasons': reasons,
            'scope': 'Focused deterministic review only. No remote merge is blocked and no production safety is certified.'}


def change_intelligence(run):
    findings = run.get('findings', [])
    lenses = []
    for category, title in LENSES:
        rows = [f for f in findings if f.get('category') == category]
        lenses.append({'category': category, 'title': title, 'finding_count': len(rows),
                       'peak_weight': max((r.get('weight', 0) for r in rows), default=0),
                       'files': sorted({r.get('file', '') for r in rows})})
    return {'lenses': lenses, 'finding_count': len(findings),
            'files_changed': run.get('facts', {}).get('files_changed', 0),
            'base_index': run.get('base_risk', 0), 'memory_adjustment': run.get('memory_contribution', 0),
            'final_index': run.get('risk_index', 0),
            'notice': 'Detector weights are priority signals, not probabilities. Lens values are not additive risk percentages.'}


def _inline(value):
    return redact(str(value or '')).replace('\n', ' ').replace('\r', ' ').replace('|', '\\|').replace('<', '&lt;').replace('>', '&gt;').replace('`', "'")


def _code(value, language=''):
    text = redact(str(value or ''))
    fence = '`' * max(3, max((len(x) for x in re.findall(r'`+', text)), default=0) + 1)
    return f'{fence}{language}\n{text}\n{fence}'


def review_markdown(raw):
    run = redact_object(raw)
    gate = release_gate(run)
    lines = ['# ORVIN Guardian — pre-merge review', '', f"## {_inline(run.get('title'))}", '',
             '| Signal | Observed result |', '|---|---|',
             f"| Suggested CI disposition | **{gate['status'].upper()}** (exit {gate['exit_code']}) |",
             f"| Priority index | {run.get('risk_index', 0)} / 100 — not an outage probability |",
             f"| Scope | {_inline(run.get('service'))} / {_inline(run.get('environment'))} |",
             f"| Memory source | {_inline(run.get('memory_source'))} |",
             f"| Applicable lessons | {len(run.get('memory_matches', []))} |",
             f"| Review ID | {_inline(run.get('id'))} |",
             f"| Input SHA256 | {_inline(run.get('diff_hash'))} |"]
    if run.get('head_sha'):
        lines.append(f"| Imported head SHA | {_inline(run['head_sha'])} |")
    lines += ['', _inline(run.get('summary')), '', '## Change-intelligence factors', '',
              '| Lens | Findings | Peak detector weight |', '|---|---:|---:|']
    for lens in change_intelligence(run)['lenses']:
        lines.append(f"| {lens['title']} | {lens['finding_count']} | {lens['peak_weight']} |")
    lines += ['', '> Weights are non-additive review signals, not measured blast radius.', '', '## Findings', '']
    for f in run.get('findings', []):
        lines += [f"### {_inline(f.get('title'))}", f"Location: {_inline(f.get('file'))}:{f.get('line', '?')}",
                  _inline(f.get('detail')), '', _code(f.get('evidence')), '']
    if not run.get('findings'):
        lines += ['No supported pattern was detected. This is not a complete correctness or security audit.', '']
    lines += ['## Memory provenance and unsuccessful fixes', '']
    for m in run.get('memory_matches', []):
        lines += [f"### {_inline(m.get('title'))}",
                  f"- Source incident: {_inline(m.get('id'))}",
                  f"- Applicability: {_inline(m.get('applicability'))}",
                  f"- Evidence label: {'synthetic demonstration fixture' if m.get('synthetic') else _inline(m.get('verification'))}",
                  f"- Prevention: {_inline(m.get('prevention'))}"]
        ids = [str(f.get('id', '')) for f in m.get('provider_facts', []) if isinstance(f, dict)]
        lines.append('- Actual recalled fact IDs: ' + (', '.join(_inline(x) for x in ids) or 'none in this review'))
        for fix in m.get('failed_fixes', []):
            lines.append('- Previously unsuccessful remedy: ' + _inline(fix))
        lines.append('')
    if not run.get('memory_matches'):
        lines += ['No applicable incident was used. Missing memory is not evidence of safety.', '']
    lines += ['## Check evidence', '']
    validation = run.get('validation')
    if validation:
        lines += [f"- Status: {_inline(validation.get('status'))}",
                  f"- Baseline exit: {validation.get('baseline', {}).get('exit_code')}",
                  f"- Patched exit: {validation.get('patched', {}).get('exit_code')}",
                  f"- Git patch applied: {validation.get('patch_applied')}",
                  _inline(validation.get('scope'))]
    else:
        lines.append('No regression check was run for this review. No verified-patch claim is made.')
    lines += ['', '## Provider observations', '']
    for name, state in run.get('provider_state', {}).items():
        lines.append(f"- {_inline(name)}: {_inline(state.get('status'))}")
    lines += ['', '## Limits', '', gate['scope'],
              'Cloud configuration is not proof of recall. Synthetic incidents are demonstrations, not real outage history.',
              'This report does not post a PR comment, install a branch-protection rule, or apply changes to a repository.', '']
    return '\n'.join(lines)
