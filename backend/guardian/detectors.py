"""Bounded deterministic evidence detectors; risk indices are not probabilities."""
from dataclasses import dataclass, field
import re
from .security import redact

@dataclass
class Change:
    path: str
    added: list = field(default_factory=list)
    removed: list = field(default_factory=list)
    context: list = field(default_factory=list)


def parse_diff(diff):
    lines = diff.splitlines()
    files = []
    current = None
    i = 0
    hunks = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('--- '):
            if i + 1 >= len(lines) or not lines[i + 1].startswith('+++ '):
                raise ValueError('Expected +++ file header after --- header.')
            old = line[4:].split('\t')[0]
            new = lines[i + 1][4:].split('\t')[0]
            path = old if new == '/dev/null' else new
            path = re.sub(r'^[ab]/', '', path)
            if path.startswith('/') or '..' in path.split('/') or len(path) > 250:
                raise ValueError('Unsupported or unsafe file path in diff.')
            current = Change(path)
            files.append(current)
            i += 2
            continue
        if line.startswith('@@'):
            if current is None:
                raise ValueError('A hunk must follow a file header.')
            m = re.match(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line)
            if not m:
                raise ValueError('Malformed unified diff hunk.')
            old_n, old_count, new_n, new_count = int(m[1]), int(m[2] or 1), int(m[3]), int(m[4] or 1)
            oc = nc = 0
            i += 1
            hunks += 1
            while oc < old_count or nc < new_count:
                if i >= len(lines):
                    raise ValueError('Truncated diff: hunk line counts do not match its header.')
                text = lines[i]
                if text.startswith('\\ No newline'):
                    i += 1
                    continue
                if not text or text[0] not in ' +-':
                    raise ValueError('Malformed or truncated diff content.')
                kind, value = text[0], text[1:]
                if kind == '+':
                    current.added.append({'line': new_n + nc, 'text': value})
                    nc += 1
                elif kind == '-':
                    current.removed.append({'line': old_n + oc, 'text': value})
                    oc += 1
                else:
                    current.context.append({'line': new_n + nc, 'text': value})
                    oc += 1
                    nc += 1
                if oc > old_count or nc > new_count:
                    raise ValueError('Diff hunk declares incorrect line counts.')
                i += 1
            continue
        if line.startswith(('+', '-')) and not line.startswith(('+++', '---')):
            raise ValueError('Change lines must be inside a valid unified diff hunk.')
        i += 1
    if not files or not hunks:
        raise ValueError('Paste a valid unified git diff, including --- / +++ and @@ headers.')
    if len(files) > 80:
        raise ValueError('This focused reviewer supports up to 80 changed files per run.')
    return files


def is_docs(path):
    p = path.lower()
    # A source file under docs/ or named readme_loader.py is still executable.
    name = p.split('/')[-1]
    return (p.endswith(('.md', '.mdx', '.rst', '.txt', '.png', '.jpg', '.jpeg', '.gif', '.webp'))
            and name not in {'requirements.txt', 'constraints.txt', 'cmakelists.txt'}
            and not name.startswith(('requirements-', 'constraints-')))


def worker_value(text):
    m = re.search(r'(?i)(?:worker_concurrency|max_workers|workers|concurrency)["\']?\s*[:=]\s*["\']?(\d+)', text)
    return int(m[1]) if m else None


def detect(files):
    findings = []
    facts = {'files_changed': len(files), 'docs_only': all(is_docs(f.path) for f in files), 'workers': None, 'old_workers': None}
    def add(category, weight, change, row, title, detail, **extra):
        findings.append({'id': f'f-{len(findings)+1}', 'category': category, 'weight': weight, 'severity': 'critical' if weight >= 75 else 'high' if weight >= 55 else 'medium', 'file': change.path, 'line': row['line'], 'evidence': redact(row['text']), 'title': title, 'detail': detail, 'memory_ids': [], **extra})
    def bindings(rows):
        text = '\n'.join(r['text'] for r in rows)
        return set(re.findall(r'(?m)^\s*(?:-\s*)?name\s*:\s*[\"\']?([A-Z][A-Z0-9_]{2,})', text)) | set(re.findall(r'(?m)^\s*([A-Z][A-Z0-9_]{2,})\s*[:=]', text))
    visible_bindings = set()
    for change in files:
        if change.path.endswith(('.yaml', '.yml', '.env', '.example')) or '.env' in change.path:
            visible_bindings |= bindings(change.added + change.context)
    for f in files:
        if is_docs(f.path):
            continue
        removed = '\n'.join(x['text'] for x in f.removed)
        oldworkers = worker_value(removed)
        for row in f.added:
            t = row['text']
            if t.lstrip().startswith(('#', '//', '--', '/*', '*')):
                continue
            workers = worker_value(t)
            if workers is None and re.search(r'(?i)value\s*:', t):
                nearby = '\n'.join(x['text'] for x in f.context + f.added if row['line'] - 3 <= x['line'] < row['line'])
                if re.search(r'WORKER_CONCURRENCY|MAX_WORKERS', nearby):
                    m = re.search(r'value\s*:\s*["\']?(\d+)', t)
                    workers = int(m[1]) if m else None
            if workers is not None:
                facts.update(workers=workers, old_workers=oldworkers)
                increasing = oldworkers is None or workers > oldworkers
                add('concurrency', 34 + (10 if oldworkers and workers >= oldworkers*3 else 0) if increasing else 12, f, row, 'Worker capacity boundary changed', f'Worker concurrency changes from {oldworkers if oldworkers is not None else "unknown"} to {workers}. Deployment capacity must be established; this is not an OOM prediction.', current_value=workers, previous_value=oldworkers)
            if re.search(r'(?i)\b(DROP\s+(?:TABLE|DATABASE)|TRUNCATE\s+(?:TABLE\s+)?)\b', t) and f.path.endswith(('.sql', '.py', '.js', '.ts')):
                add('migration', 88, f, row, 'Destructive database operation', 'This added statement can remove persisted data. Verify backup, rollback and intended scope before deployment.')
            if re.search(r'(?i)\bDELETE\s+FROM\b', t) and not re.search(r'(?i)\bWHERE\b', t):
                add('migration', 76, f, row, 'Potential unbounded deletion', 'No WHERE clause is visible on this added line; inspect the full statement before approval.')
            if re.search(r'(?i)privileged\s*:\s*true|"Action"\s*:\s*"\*"|chmod\s+777|0\.0\.0\.0/0', t):
                add('permissions', 78, f, row, 'Broad permission or network exposure', 'A broad privilege/network pattern was added. Context and an explicit exception review are required.')
            if re.search(r'\b(?:gsk_[A-Za-z0-9_-]{12,}|AKIA[A-Z0-9]{16}|ghp_[A-Za-z0-9]{16,})\b', t) or re.search(r'(?i)(?:PASSWORD|SECRET_KEY|API_KEY)\s*["\']?\s*[:=]\s*["\'][^"\']{6,}["\']', t):
                if not re.search(r'getenv|environ|REDACTED|example|placeholder', t, re.I):
                    add('secret_drift', 86, f, row, 'Possible embedded credential', 'A literal credential pattern appears in an added line. Values are redacted before storage and provider requests; rotate any real exposed credential.')
            if f.path.split('/')[-1] in {'requirements.txt', 'constraints.txt', 'pyproject.toml', 'package.json', 'Dockerfile'}:
                m = re.search(r'([A-Za-z][A-Za-z0-9_-]*)\s*(?:==|>=|~=|["\']?\s*:\s*["\']\^?)(\d+)\.(\d+)', t)
                if m:
                    previous = re.search(re.escape(m[1]) + r'\s*(?:==|>=|~=|["\']?\s*:\s*["\']\^?)(\d+)\.', removed)
                    if previous and previous[1] != m[2]:
                        add('dependency', 38, f, row, 'Major dependency version changed', f'{m[1]} changes major version {previous[1]} → {m[2]}. Compatibility must be demonstrated, not assumed.', package=m[1])
            # These signals inspect added executable/configuration lines, not removed text.
            if re.search(r'(?i)\bDROP\s+COLUMN\b|\b(?:op|batch_op)\.drop_column\s*\(', t) and f.path.endswith(('.sql', '.py')):
                add('migration', 82, f, row, 'Destructive column removal', 'A column removal can break older application versions. Check staged rollout, readers, backups, and rollback; no database was contacted.')
            if (f.path.split('/')[-1].lower().startswith('dockerfile') or f.path.endswith(('.yaml', '.yml'))) and re.search(r'(?i)^\s*USER\s+(?:root|0)(?:\s|$)|\b(?:runAsUser|user)\s*:\s*[\"\']?(?:0(?::0)?|root)[\"\']?(?:\s|$)', t):
                add('permissions', 58, f, row, 'Container configured as root', 'An explicit root container identity was added. Review least privilege and document any necessary exception; this does not inspect the running image.')
            refs = re.findall(r'(?:os\.)?(?:getenv|environ\.get)\s*\(\s*[\"\']([A-Z][A-Z0-9_]+)[\"\']|(?:os\.)?environ\s*\[\s*[\"\']([A-Z][A-Z0-9_]+)[\"\']', t)
            old_refs = set(re.findall(r'[A-Z][A-Z0-9_]{2,}', removed))
            for pair in refs:
                name = next((x for x in pair if x), '')
                if re.search(r'TOKEN|SECRET|PASSWORD|API_KEY|AUTH', name) and name not in old_refs and name not in visible_bindings:
                    add('secret_drift', 32, f, row, 'New secret reference needs deployment evidence', f'{name} is newly referenced, but no matching binding is visible in this diff. Check the target secret manager/manifests. Absence from a diff does not prove the production secret is missing.', config_key=name)
                    break
            if re.search(r'(?i)timeout(?:_seconds|_ms)?["\']?\s*[:=]\s*\d+', t):
                add('timeout', 25, f, row, 'Timeout behavior changed', 'Check service-specific latency and failure history before changing this boundary.')
    for finding in findings:
        if finding['category'] == 'dependency':
            package = finding.get('package', '').lower()
            if package == 'numpy':
                finding['detail'] += ' For NumPy, check compiled-extension ABI compatibility and rebuild/test wheels when required. A major upgrade alone does not establish an incompatibility.'
            elif package == 'pydantic':
                finding['detail'] += ' For Pydantic, inspect validator/model API changes and BaseSettings migration to pydantic-settings. No application imports were executed.'
    # One detector contribution per unique location/category; avoid duplicate amplification.
    unique = {(f['file'], f['line'], f['category']): f for f in findings}
    return list(unique.values()), facts


def base_score(findings):
    weights = sorted((f['weight'] for f in findings), reverse=True)
    return min(100, weights[0] + min(10, sum(weights[1:]) // 8)) if weights else 0


def dependency_packages(incident):
    text = incident.get('title', '') + ' ' + incident.get('root_cause', '')
    return set(re.findall(r'\b(?:numpy|pydantic|torch|tensorflow|fastapi|django|pandas)\b', text.lower()))


def assess_memories(incidents, findings, service, environment, facts, allowed_ids=None):
    categories = {f['category'] for f in findings}
    used, rejected = [], []
    for m in incidents:
        reason = None
        if m.get('status') != 'active': reason = 'Lesson is retired or superseded.'
        elif m['service'] != service: reason = 'Different service; no cross-service assumption made.'
        elif m['environment'] != environment: reason = 'Different environment.'
        elif m['category'] not in categories: reason = 'No matching current code evidence; keyword overlap is insufficient.'
        elif m.get('verification') == 'unverified': reason = 'Unverified draft; not used to enforce a risk rule.'
        elif m['category'] == 'dependency' and dependency_packages(m) and not dependency_packages(m).intersection({f.get('package', '').lower() for f in findings if f['category'] == 'dependency'}): reason = 'Different dependency package; a category match alone is insufficient.'
        elif allowed_ids is not None and m['id'] not in allowed_ids: reason = 'Not corroborated by this Hindsight recall.'
        if reason:
            rejected.append({'id': m['id'], 'title': m['title'], 'reason': reason})
        else:
            item = dict(m)
            item['applicability'] = 'Same service, environment and detected change category.'
            if m['category'] == 'concurrency' and m.get('max_workers') is not None and facts['workers'] is not None:
                item['constraint_violated'] = facts['workers'] > m['max_workers']
                item['applicability'] += f" Current {facts['workers']} workers {'exceed' if item['constraint_violated'] else 'satisfy'} recorded bound {m['max_workers']}."
            used.append(item)
    return used[:8], rejected[:30]


def score_with_memory(base, findings, memories):
    score = base
    contribution = 0
    for m in memories:
        if m.get('constraint_violated') is True:
            contribution = max(contribution, 35)
        elif m.get('constraint_violated') is False and all(f['category'] == 'concurrency' for f in findings):
            contribution = min(contribution, -18)
        elif contribution <= 0:
            contribution = max(contribution, 16)
    score = max(0, min(100, score + contribution))
    return score, score - base
