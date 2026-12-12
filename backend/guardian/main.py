import asyncio
from collections import defaultdict
from contextlib import asynccontextmanager
import hashlib
import hmac
import json
import logging
from pathlib import Path
import re
import time
import uuid
from urllib.parse import urlparse
import httpx
from fastapi import FastAPI, Depends, Header, HTTPException, Request, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from . import config
from .store import Store, now
from .security import Sessions, RateLimiter, redact
from .models import Login, Connections, ReviewInput, IncidentInput, FeedbackInput, RetireInput, PRInput, DraftInput
from .providers import Providers, ProviderError
from .engine import Engine
from .fixtures import SCENARIOS, DEMO_INCIDENTS
from .reporting import review_markdown

logger = logging.getLogger('guardian')


class BodyLimit:
    def __init__(self, app, max_bytes=150000):
        self.app, self.max_bytes = app, max_bytes
    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        if scope['method'] not in {'POST', 'PUT', 'PATCH'}:
            return await self.app(scope, receive, send)
        messages, size = [], 0
        while True:
            msg = await receive()
            if msg['type'] == 'http.disconnect': return
            size += len(msg.get('body', b''))
            if size > self.max_bytes:
                return await JSONResponse({'detail': 'Request exceeds the 150 KB limit.'}, status_code=413)(scope, receive, send)
            messages.append(msg)
            if not msg.get('more_body', False): break
        async def replay():
            return messages.pop(0) if messages else await receive()
        await self.app(scope, replay, send)


def create_app(data_dir=None, providers=None):
    directory = Path(data_dir) if data_dir else config.DATA
    directory.mkdir(parents=True, exist_ok=True)
    store = Store(directory / 'guardian.sqlite3')
    sessions = Sessions(store, directory)
    provider = providers or Providers()
    engine = Engine(store, provider)
    limiter = RateLimiter()
    app = FastAPI(title='ORVIN Guardian', description='Evidence-driven engineering memory. Risk indices are not probabilities.', version='2.1.0')
    app.state.store, app.state.engine, app.state.providers = store, engine, provider
    app.add_middleware(BodyLimit)

    @app.middleware('http')
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        if request.url.path.startswith('/api'):
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.exception_handler(ValueError)
    async def value_error(request, exc):
        return JSONResponse({'detail': str(exc)}, status_code=422)

    @app.exception_handler(ProviderError)
    async def provider_error(request, exc):
        return JSONResponse({'detail': str(exc)}, status_code=503)

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        trace = uuid.uuid4().hex[:12]
        logger.error('Unhandled request error trace=%s type=%s', trace, type(exc).__name__)
        return JSONResponse({'detail': 'An unexpected error occurred. Retry or check the server log.', 'trace_id': trace}, status_code=500)

    def workspace(authorization: str | None = Header(None)):
        return sessions.verify(authorization)

    def budget(wid, expensive=False):
        limiter.check('api:' + wid, 50)
        if expensive:
            limiter.check('provider:' + wid, 12)
            limiter.check('global-provider', 50)

    @app.get('/health')
    def health():
        with store.connection() as c: c.execute('SELECT 1').fetchone()
        return {'status': 'ok', 'database': 'connected', 'version': '2.1.0'}

    @app.get('/api/auth/config')
    def auth_config():
        return {'password_required': bool(config.PASSWORD), 'session_mode': 'password-protected isolated workspaces' if config.PASSWORD else 'isolated demo workspaces', 'version': '2.1.0'}

    @app.post('/api/auth/session')
    def session(body: Login, request: Request):
        ip = request.client.host if request.client else 'unknown'
        limiter.check('login:' + ip, 15)
        if config.PASSWORD and not hmac.compare_digest(body.password, config.PASSWORD):
            raise HTTPException(401, 'Incorrect workspace password.')
        token, wid = sessions.create()
        return {'token': token, 'workspace': wid, 'expires_in_days': 7}

    @app.get('/api/bootstrap')
    def bootstrap(wid=Depends(workspace)):
        incidents = store.list('incidents', wid)
        runs = store.list('runs', wid)
        return {'workspace': wid, 'engine_version': config.ENGINE_VERSION, 'providers': provider.status(wid), 'scenarios': SCENARIOS, 'incidents': incidents, 'runs': runs[:30], 'events': store.list('events', wid, 50), 'stats': {'reviews': len(runs), 'incidents': len(incidents), 'failed_fixes': sum(len(x.get('failed_fixes', [])) for x in incidents), 'cloud_confirmed': sum(x.get('sync', {}).get('status') == 'confirmed' for x in incidents)}, 'password_protected': bool(config.PASSWORD)}

    @app.get('/api/connections')
    def connection_status(wid=Depends(workspace)):
        return provider.status(wid)

    @app.post('/api/connections')
    def connections(body: Connections, wid=Depends(workspace)):
        budget(wid)
        current = provider.credentials(wid)
        provider.runtime[wid] = {'hindsight_key': body.hindsight_key or current['hindsight_key'], 'groq_key': body.groq_key or current['groq_key'], 'groq_model': body.groq_model}
        return provider.status(wid)

    @app.post('/api/connections/test')
    async def connection_test(wid=Depends(workspace)):
        budget(wid, True)
        return await provider.test(wid)

    @app.post('/api/incidents/draft')
    async def draft_incident(body: DraftInput, wid=Depends(workspace)):
        budget(wid, True)
        return await provider.draft(wid, body.logs, body.service, body.environment)

    @app.post('/api/incidents')
    async def incident(body: IncidentInput, tasks: BackgroundTasks, wid=Depends(workspace)):
        budget(wid)
        item = engine.add_incident(wid, body.model_dump())
        if provider.status(wid)['hindsight_configured']:
            tasks.add_task(engine.sync, wid, item['id'])
            if item.get('supersedes'):
                tasks.add_task(engine.sync, wid, item['supersedes'])
        return item

    @app.post('/api/demo/seed')
    async def seed(tasks: BackgroundTasks, wid=Depends(workspace)):
        budget(wid)
        existing = {x['title'] for x in store.list('incidents', wid)}
        added = []
        for data in DEMO_INCIDENTS:
            if data['title'] not in existing:
                item = engine.add_incident(wid, data, source='synthetic_fixture')
                added.append(item)
                if provider.status(wid)['hindsight_configured']:
                    tasks.add_task(engine.sync, wid, item['id'])
        return {'added': len(added), 'message': 'Synthetic fixtures saved locally. Any cloud synchronization is separately reported.', 'incidents': added}

    @app.post('/api/incidents/{ident}/sync')
    async def sync(ident: str, wid=Depends(workspace)):
        budget(wid, True)
        if not store.get('incidents', wid, ident): raise HTTPException(404, 'Incident not found in this workspace.')
        return await engine.sync(wid, ident)

    @app.post('/api/incidents/{ident}/verify')
    async def verify(ident: str, wid=Depends(workspace)):
        budget(wid, True)
        if not store.get('incidents', wid, ident): raise HTTPException(404, 'Incident not found in this workspace.')
        return await engine.verify(wid, ident)

    @app.post('/api/incidents/{ident}/retire')
    def retire(ident: str, body: RetireInput, wid=Depends(workspace)):
        budget(wid)
        item = store.get('incidents', wid, ident)
        if not item: raise HTTPException(404, 'Incident not found in this workspace.')
        item.update(status='retired', retirement_reason=redact(body.reason))
        item['sync'] = {'status': 'needs_sync', 'message': 'Local lesson retired. Sync the document to update Hindsight.'}
        store.save('incidents', wid, item)
        store.event(wid, 'retire', 'Lesson retired', item['title'])
        return item

    @app.post('/api/reviews')
    async def review(body: ReviewInput, wid=Depends(workspace)):
        budget(wid, True)
        if len(store.list('runs', wid)) >= 200: raise HTTPException(429, 'Workspace review limit reached (200). Export your work and start a new workspace.')
        return await engine.review(wid, body)

    @app.post('/api/compare')
    async def compare(body: ReviewInput, wid=Depends(workspace)):
        budget(wid, True)
        if len(store.list('runs', wid)) > 197: raise HTTPException(429, 'Workspace review limit reached.')
        return await engine.compare(wid, body)

    @app.get('/api/reviews/{ident}')
    def get_review(ident: str, wid=Depends(workspace)):
        result = store.get('runs', wid, ident)
        if not result: raise HTTPException(404, 'Review not found in this workspace.')
        return result

    @app.get('/api/reviews/{ident}/report')
    def report(ident: str, wid=Depends(workspace)):
        run = store.get('runs', wid, ident)
        if not run: raise HTTPException(404, 'Review not found in this workspace.')
        return Response(review_markdown(run), media_type='text/markdown', headers={'Content-Disposition': 'attachment; filename=guardian-review.md'})

    @app.post('/api/reviews/{ident}/validate')
    async def validate(ident: str, wid=Depends(workspace)):
        budget(wid)
        if not store.get('runs', wid, ident): raise HTTPException(404, 'Review not found in this workspace.')
        return await asyncio.to_thread(engine.validate, wid, ident)

    @app.post('/api/reviews/{ident}/feedback')
    async def feedback(ident: str, body: FeedbackInput, tasks: BackgroundTasks, wid=Depends(workspace)):
        budget(wid)
        run = store.get('runs', wid, ident)
        if not run: raise HTTPException(404, 'Review not found in this workspace.')
        if len(run.get('feedback', [])) >= 10: raise HTTPException(429, 'Feedback limit reached for this review.')
        report = {**body.model_dump(), 'created_at': now(), 'source': 'human_reported'}
        run.setdefault('feedback', []).append(report)
        store.save('runs', wid, run)
        data = dict(title=f"{body.outcome.title()} remedy: {run['title']}"[:200], service=run['service'], environment=run['environment'], category=run['findings'][0]['category'] if run['findings'] else 'other', description=f"Human-reported outcome for review {ident}: {redact(body.notes)}", root_cause='Outcome reported by a reviewer; no production verification is inferred.', prevention=redact(body.remedy) if body.outcome == 'passed' else 'Do not assume the previous attempted remedy resolved the underlying issue. Reassess against current evidence.', failed_fixes=[redact(body.remedy)] if body.outcome == 'failed' else [], verification='unverified' if body.outcome == 'unknown' else 'human_confirmed', max_workers=None, synthetic=any(m.get('synthetic') for m in run['memory_matches']))
        item = engine.add_incident(wid, data, source='human_feedback')
        if provider.status(wid)['hindsight_configured']: tasks.add_task(engine.sync, wid, item['id'])
        store.event(wid, 'feedback', 'Remedy outcome recorded · ' + body.outcome, run['title'], run_id=ident)
        return {'feedback': report, 'incident': item}

    @app.post('/api/github/import')
    async def github_import(body: PRInput, wid=Depends(workspace)):
        budget(wid, True)
        m = re.fullmatch(r'https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/pull/(\d+)/?', body.url)
        if not m: raise HTTPException(422, 'Use a public https://github.com/owner/repository/pull/123 URL.')
        owner, repo, number = m.groups()
        base = f'https://api.github.com/repos/{owner}/{repo}/pulls/{number}'
        headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'ORVIN-Guardian'}
        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
                res = await client.get(base, headers=headers)
                if res.status_code != 200: raise HTTPException(502, f'GitHub returned HTTP {res.status_code}. Only public PRs are supported; unauthenticated GitHub rate limits apply.')
                pr = res.json()
                r = await client.get(base + '/files', params={'per_page': 60}, headers=headers)
                if r.status_code != 200: raise HTTPException(502, 'GitHub changed-file fetch failed.')
                changes = r.json()
            parts, missing = [], []
            for f in changes:
                if not f.get('patch'): missing.append(f['filename']); continue
                old = f.get('previous_filename', f['filename'])
                old_path = '/dev/null' if f['status'] == 'added' else 'a/' + old
                new_path = '/dev/null' if f['status'] == 'removed' else 'b/' + f['filename']
                parts.append(f"--- {old_path}\n+++ {new_path}\n{f['patch']}\n")
            diff = ''.join(parts)
            if len(diff) > 45000: raise HTTPException(422, 'PR diff exceeds the focused reviewer limit. Select a smaller change instead; no partial safe result is claimed.')
            if not diff: raise HTTPException(422, 'GitHub provided no analysable text patches.')
            return {'title': pr['title'][:200], 'diff': diff, 'head_sha': pr['head']['sha'], 'source_url': body.url, 'context_incomplete': bool(missing) or pr.get('changed_files', 0) > len(changes), 'omitted_files': missing, 'notice': 'Head SHA captured at import. Re-import after the PR changes. GitHub can omit large/binary patches; this is not a full-repository review.'}
        except HTTPException: raise
        except Exception: raise HTTPException(502, 'Could not retrieve this public GitHub PR. Check connectivity and retry.')

    @app.get('/api/export')
    def export(wid=Depends(workspace)):
        return {'exported_at': now(), 'engine_version': config.ENGINE_VERSION, 'workspace': wid, 'incidents': store.list('incidents', wid), 'reviews': store.list('runs', wid), 'events': store.list('events', wid), 'note': 'No API credentials or session tokens are included.'}

    if (config.BUILD_DIR/'assets').exists():
        app.mount('/assets', StaticFiles(directory=config.BUILD_DIR/'assets'), name='assets')

    @app.get('/{path:path}', include_in_schema=False)
    def frontend(path: str):
        if path.startswith('api/') or path == 'api': raise HTTPException(404, 'API route not found.')
        if (config.BUILD_DIR/'index.html').exists():
            return FileResponse(config.BUILD_DIR/'index.html', headers={'Cache-Control': 'no-cache'})
        return HTMLResponse('<h1>ORVIN Guardian</h1><p>Build the web app: <code>cd web && npm ci && npm run build</code></p><p>API docs: <a href="/docs">/docs</a></p>', status_code=503)
    return app

app = create_app()
