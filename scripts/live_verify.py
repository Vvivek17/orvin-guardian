"""Bounded live integration verification using one isolated synthetic test bank.

Reads keys from .env/environment, never saves them or prints response contents.
Creates ONE synthetic incident in a NEW bank; does not modify existing banks.
Optional GUARDIAN_EXISTING_BANK_FOR_READONLY checks an existing bank read-only.
"""
import asyncio
import json
import os
from pathlib import Path
import tempfile
import time
from urllib.parse import urlparse
import uuid

from guardian import config
from guardian.engine import Engine
from guardian.fixtures import DEMO_INCIDENTS, SCENARIOS
from guardian.models import ReviewInput
from guardian.providers import Providers, ProviderError
from guardian.store import Store, now

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'artifacts' / 'live-verification' / 'full-verification.json'


async def main():
    if not config.HINDSIGHT_KEY or not config.GROQ_KEY:
        raise SystemExit('Both provider keys must be configured locally. No keys were printed.')
    if config.HINDSIGHT_URL != 'https://api.hindsight.vectorize.io':
        raise SystemExit('This verification script is restricted to the official Hindsight Cloud endpoint.')
    p = Providers()
    workspace = 'verification-' + uuid.uuid4().hex
    report = {'started_at': now(), 'scope': 'Live core integration flow, synthetic fixture only', 'provider_model': config.GROQ_MODEL, 'credentials_in_report': False, 'existing_cloud_memories_modified': False, 'checks': {}, 'requests': []}
    original_request = p.request

    async def counted_request(method, url, key='', body=None, timeout=45):
        report['requests'].append({'method': method, 'host': urlparse(url).netloc, 'path': urlparse(url).path})
        return await original_request(method, url, key, body, timeout)

    p.request = counted_request
    start = time.monotonic()

    def save():
        DEST.parent.mkdir(parents=True, exist_ok=True)
        DEST.write_text(json.dumps(report, indent=2))

    def record(name, passed, **details):
        report['checks'][name] = {'status': 'passed' if passed else 'failed', **details}
        print(json.dumps({'check': name, **report['checks'][name]}), flush=True)
        save()

    def find_case(ident):
        return next(s for s in SCENARIOS if s['id'] == ident)

    try:
        states = await p.test(workspace)
        record('provider_authentication', states['hindsight']['status'] == 'connected' and states['groq']['status'] == 'connected', hindsight=states['hindsight']['status'], groq=states['groq']['status'], configured_model=config.GROQ_MODEL)
        if report['checks']['provider_authentication']['status'] != 'passed':
            return report

        existing = os.getenv('GUARDIAN_EXISTING_BANK_FOR_READONLY', '')
        if existing:
            original_bank = p.bank
            try:
                p.bank = lambda _: existing
                facts = await p.recall(workspace, 'Atlas production worker concurrency incident and approved worker limit', 'atlas-inference', 'production')
                mapping = Engine.map_facts(facts)
                record('existing_bank_recall_after_fix', bool(mapping), returned_facts=len(facts), linked_documents=len(mapping), action='read-only recall; no existing memory updated')
            finally:
                p.bank = original_bank

        with tempfile.TemporaryDirectory(prefix='guardian-live-verification-') as td:
            store = Store(Path(td) / 'verification.sqlite3')
            engine = Engine(store, p)
            item = engine.add_incident(workspace, DEMO_INCIDENTS[0], source='synthetic_fixture_live_verification')
            report['created_test_bank'] = p.bank(workspace)
            report['created_test_document'] = item['id']
            synced = await engine.sync(workspace, item['id'])
            record('hindsight_retain', synced['sync']['status'] == 'accepted', state=synced['sync']['status'])
            if synced['sync']['status'] != 'accepted':
                report['checks']['hindsight_retain']['message'] = synced['sync'].get('message')
                return report

            verified = None
            attempts = []
            for attempt in range(6):
                if attempt:
                    await asyncio.sleep(5)
                try:
                    verified = await engine.verify(workspace, item['id'])
                    attempts.append({'attempt': attempt + 1, 'status': verified['sync']['status']})
                    if verified['sync']['status'] == 'confirmed':
                        break
                except ProviderError as exc:
                    attempts.append({'attempt': attempt + 1, 'status': 'provider_error', 'message': str(exc)})
            confirmed = verified and verified['sync']['status'] == 'confirmed'
            record('hindsight_document_linked_recall', bool(confirmed), attempts=attempts, fact_ids=verified['sync'].get('fact_ids', []) if verified else [])
            if not confirmed:
                return report

            sample = find_case('concurrency')
            request = ReviewInput(title=sample['title'], diff=sample['diff'], service='atlas-inference', environment='production', use_ai=False)
            comparison = await engine.compare(workspace, request)
            baseline, learned = comparison['baseline'], comparison['learned']
            record('fair_memory_comparison', baseline['diff_hash'] == learned['diff_hash'] and baseline['risk_index'] == 44 and learned['risk_index'] == 79 and learned['memory_source'] == 'hindsight' and bool(learned['memory_matches']), baseline_index=baseline['risk_index'], memory_index=learned['risk_index'], same_input_hash=baseline['diff_hash'] == learned['diff_hash'], memory_source=learned['memory_source'], applied_incidents=len(learned['memory_matches']))
            record('failed_fix_memory', any(len(m.get('failed_fixes', [])) >= 2 for m in learned['memory_matches']), recalled_unsuccessful_fixes=sum(len(m.get('failed_fixes', [])) for m in learned['memory_matches']))

            reviewed = await engine.review(workspace, request.model_copy(update={'use_ai': True}))
            reflect = reviewed.get('reflection') or {}
            narrative = reviewed.get('narrative') or {}
            record('hindsight_reflection', reflect.get('status') == 'completed', state=reflect.get('status', 'not_requested'), has_source_evidence=bool(reflect.get('based_on')), message=reflect.get('message'))
            record('groq_evidence_explanation', narrative.get('status') == 'completed', state=narrative.get('status', 'not_requested'), model=narrative.get('model'), usage=narrative.get('usage'), message=narrative.get('message'))

            validation = await asyncio.to_thread(engine.validate, workspace, reviewed['id'])
            record('trusted_patch_regression', validation['status'] == 'focused_checks_passed' and validation['baseline']['exit_code'] == 1 and validation['patched']['exit_code'] == 0 and validation['patch_applied'], baseline_exit=validation['baseline']['exit_code'], patched_exit=validation['patched']['exit_code'], patch_applied=validation['patch_applied'], scope=validation['scope'])

            docs = await engine.review(workspace, request.model_copy(update={'title': 'Documentation negative control', 'diff': find_case('docs')['diff'], 'use_ai': False}))
            record('docs_negative_control', docs['risk_index'] == 0 and not docs['memory_matches'], priority_index=docs['risk_index'], applied_incidents=len(docs['memory_matches']), memory_source=docs['memory_source'])

            unrelated = await engine.review(workspace, request.model_copy(update={'service': 'unrelated-service', 'use_ai': False}))
            record('service_scope_rejection', not unrelated['memory_matches'] and unrelated['memory_contribution'] == 0, applied_incidents=len(unrelated['memory_matches']), memory_contribution=unrelated['memory_contribution'])

            mitigated = await engine.review(workspace, request.model_copy(update={'title': 'Already-mitigated change', 'diff': find_case('mitigated')['diff'], 'use_ai': False}))
            record('already_mitigated_constraint', mitigated['risk_index'] < mitigated['base_risk'] and bool(mitigated['memory_matches']) and mitigated['memory_matches'][0].get('constraint_violated') is False, priority_index=mitigated['risk_index'], base_index=mitigated['base_risk'], applied_incidents=len(mitigated['memory_matches']))

            count_before = len(store.list('incidents', workspace))
            draft = await p.draft(workspace, 'Synthetic test log: inference worker count changed from 2 to 8. Model allocation failures followed. Restarting workers did not resolve the observed allocation failures. Root cause has not yet been confirmed.', 'atlas-inference', 'production')
            record('groq_unverified_draft', draft['verification'] == 'unverified' and draft['max_workers'] is None and len(store.list('incidents', workspace)) == count_before, verification=draft['verification'], invented_worker_bound=draft['max_workers'] is not None, automatically_saved=False)

            reopened = Store(Path(td) / 'verification.sqlite3')
            record('local_persistence_reopen', reopened.get('incidents', workspace, item['id']) is not None and reopened.get('runs', workspace, reviewed['id']) is not None, incident_present=True, review_present=True)
            report['created_synthetic_incidents'] = 1
            report['production_repository_executed'] = False
            report['production_deployment_verified'] = False
        return report
    except Exception as exc:
        report['unexpected_failure'] = {'type': type(exc).__name__, 'message': str(exc)[:500] if isinstance(exc, ProviderError) else 'See failing check; no raw credentials or response bodies were logged.'}
        return report
    finally:
        p.runtime.clear()
        report['request_count'] = len(report['requests'])
        report['duration_seconds'] = round(time.monotonic() - start, 2)
        report['completed_at'] = now()
        expected = {'provider_authentication', 'hindsight_retain', 'hindsight_document_linked_recall', 'fair_memory_comparison', 'failed_fix_memory', 'hindsight_reflection', 'groq_evidence_explanation', 'trusted_patch_regression', 'docs_negative_control', 'service_scope_rejection', 'already_mitigated_constraint', 'groq_unverified_draft', 'local_persistence_reopen'}
        report['status'] = 'passed' if expected.issubset(report['checks']) and all(c['status'] == 'passed' for c in report['checks'].values()) and not report.get('unexpected_failure') else 'incomplete_or_failed'
        save()
        print(json.dumps({'overall': report['status'], 'checks': len(report['checks']), 'requests': report['request_count'], 'duration_seconds': report['duration_seconds'], 'report': str(DEST.relative_to(ROOT))}), flush=True)


if __name__ == '__main__':
    result = asyncio.run(main())
    raise SystemExit(0 if result.get('status') == 'passed' else 1)
