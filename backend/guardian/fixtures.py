"""Clearly synthetic, reproducible engineering cases. No preset overrides submitted input."""
import difflib
import json


def diff(path, before, after):
    return ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), fromfile='a/' + path, tofile='b/' + path))

CONFIG_BEFORE = json.dumps({'service': 'atlas-inference', 'worker_concurrency': 2, 'deployment': 'shared-gpu'}, indent=2) + '\n'
CONFIG_AFTER = json.dumps({'service': 'atlas-inference', 'worker_concurrency': 8, 'deployment': 'shared-gpu'}, indent=2) + '\n'
SCENARIOS = [
    dict(id='concurrency', title='Scale inference workers', subtitle='A capacity-sensitive deployment change', category='concurrency', service='atlas-inference', diff=diff('deploy/inference.json', CONFIG_BEFORE, CONFIG_AFTER)),
    dict(id='migration', title='Destructive database migration', subtitle='An intrinsic risk, even without memory', category='migration', service='atlas-inference', diff=diff('migrations/021_cleanup.sql', 'SELECT count(*) FROM predictions;\n', 'DROP TABLE predictions;\n')),
    dict(id='docs', title='Harmless Redis documentation', subtitle='A negative control for irrelevant recall', category='other', service='atlas-inference', diff=diff('README.md', '# Cache setup\nUse the cache for local development.\n', '# Redis cache setup\nUse Redis for local development.\n')),
    dict(id='dependency', title='Major dependency upgrade', subtitle='Compatibility evidence, not keyword alarms', category='dependency', service='atlas-inference', diff=diff('requirements.txt', 'numpy==1.26.4\npydantic==2.10.0\n', 'numpy==2.1.0\npydantic==2.10.0\n')),
    dict(id='mitigated', title='Workers within the learned limit', subtitle='Memory can recognize a valid mitigation', category='concurrency', service='atlas-inference', diff=diff('deploy/inference.json', CONFIG_BEFORE, CONFIG_AFTER.replace('"worker_concurrency": 8', '"worker_concurrency": 4'))),
]
SCENARIOS += [
    dict(id='secret-reference', title='New secret reference', subtitle='A binding must be checked, not assumed missing', category='secret_drift', service='atlas-inference', diff=diff('app/cache.py', 'import os\nCACHE_ENABLED = False\n', 'import os\nCACHE_ENABLED = True\nREDIS_AUTH_TOKEN = os.environ["REDIS_AUTH_TOKEN"]\n')),
    dict(id='pydantic', title='Pydantic major migration', subtitle='Package-specific compatibility context', category='dependency', service='atlas-inference', diff=diff('requirements.txt', 'pydantic==1.10.15\n', 'pydantic==2.10.0\n')),
    dict(id='column-drop', title='Drop a database column', subtitle='Review rollout and rollback before removal', category='migration', service='atlas-inference', diff=diff('migrations/022_remove.sql', 'SELECT legacy_id FROM predictions;\n', 'ALTER TABLE predictions DROP COLUMN legacy_id;\n')),
    dict(id='root-container', title='Container root identity', subtitle='A least-privilege review signal', category='permissions', service='atlas-inference', diff=diff('Dockerfile', 'FROM python:3.12-slim\nUSER appuser\n', 'FROM python:3.12-slim\nUSER root\n')),
]
DEMO_INCIDENTS = [
    dict(title='Atlas workers exhausted the shared GPU budget', service='atlas-inference', environment='production', category='concurrency', description='Synthetic fixture incident: raising worker_concurrency from 2 to 8 exceeded the shared deployment budget. The approved configuration guard limits this fixture to four workers. This is not a measured CUDA benchmark.', root_cause='Each process loads a model replica; unrestricted concurrency exceeded this service’s approved deployment capacity.', prevention='For atlas-inference production on the shared-gpu deployment, require worker_concurrency <= 4. Re-evaluate after any hardware or model change.', failed_fixes=['Restarting all workers reproduced the failure.', 'Increasing request timeouts did not address capacity.'], verification='fixture_verified', max_workers=4, synthetic=True),
    dict(title='NumPy extension compatibility failed during deployment', service='atlas-inference', environment='production', category='dependency', description='Synthetic postmortem: a major NumPy upgrade was deployed before the service’s compiled extension compatibility suite ran.', root_cause='The deployment did not validate the compiled extension against the new NumPy major version.', prevention='Run the service-specific compiled-extension compatibility suite and rebuild its wheels before approving a major NumPy upgrade. Do not assume every NumPy 2 deployment is incompatible.', failed_fixes=['Restarting the container did not change the incompatible wheel.'], verification='human_confirmed', max_workers=None, synthetic=True),
    dict(title='Staging worker limit from a retired deployment', service='atlas-inference', environment='staging', category='concurrency', description='Synthetic historical staging incident. A two-worker limit applied only to an old staging deployment.', root_cause='An older staging host had a smaller allocation.', prevention='Historical only: never apply this staging constraint to production.', failed_fixes=[], verification='human_confirmed', max_workers=2, synthetic=True),
]
CHECK_SCRIPT = '''import json, sys
from pathlib import Path
config = json.loads(Path("deploy/inference.json").read_text())
policy = json.loads(Path("approved-policy.json").read_text())
actual = config["worker_concurrency"]
limit = policy["max_workers"]
if actual > limit:
    print(f"FAIL: worker_concurrency={actual} exceeds incident-backed fixture policy {limit}")
    sys.exit(1)
print(f"PASS: worker_concurrency={actual} is within incident-backed fixture policy {limit}")
'''
