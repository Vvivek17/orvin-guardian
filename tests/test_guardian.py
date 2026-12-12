import hashlib
import json
from pathlib import Path
import time
import httpx
from fastapi.testclient import TestClient
from guardian import config
from guardian.main import create_app
from guardian.providers import Providers
from guardian.security import redact
from guardian.fixtures import SCENARIOS
from guardian.store import Store


def test_health_and_auth(client):
    assert client.get('/health').json()['database'] == 'connected'
    for endpoint in ['/api/bootstrap', '/api/export', '/api/connections']:
        assert client.get(endpoint).status_code == 401
        assert client.get(endpoint, headers={'Authorization':'Bearer invalid'}).status_code == 401


def test_password_is_required_when_enabled(client, monkeypatch):
    monkeypatch.setattr(config, 'PASSWORD', 'correct-workspace-pass')
    assert client.get('/api/auth/config').json()['password_required']
    assert client.post('/api/auth/session', json={'password':'bad'}).status_code == 401
    assert client.post('/api/auth/session', json={'password':'correct-workspace-pass'}).status_code == 200


def test_workspace_isolation(client, auth, case):
    client.post('/api/demo/seed', json={}, headers=auth)
    r = client.post('/api/reviews', json=case, headers=auth).json()
    other = {'Authorization':'Bearer ' + client.post('/api/auth/session', json={}).json()['token']}
    assert client.get('/api/bootstrap', headers=other).json()['stats']['incidents'] == 0
    assert client.get('/api/reviews/' + r['id'], headers=other).status_code == 404
    assert client.post('/api/reviews/' + r['id'] + '/validate', json={}, headers=other).status_code == 404
    incident = client.get('/api/bootstrap', headers=auth).json()['incidents'][0]
    assert client.post('/api/incidents/' + incident['id'] + '/sync', json={}, headers=other).status_code == 404


def test_empty_bank_does_not_fabricate_memory(client, auth, case):
    r = client.post('/api/reviews', json=case, headers=auth)
    assert r.status_code == 200, r.text
    r = r.json()
    assert r['risk_index'] == r['base_risk'] == 44
    assert r['memory_matches'] == []
    assert r['memory_contribution'] == 0
    assert r['validation'] is None
    assert r['provider_state']['recall']['status'] == 'local_only'


def test_learning_comparison_and_real_patch_check(client, auth, case):
    assert client.post('/api/demo/seed', json={}, headers=auth).json()['added'] == 3
    assert client.post('/api/demo/seed', json={}, headers=auth).json()['added'] == 0
    response = client.post('/api/compare', json=case, headers=auth)
    assert response.status_code == 200, response.text
    c = response.json()
    assert c['baseline']['diff_hash'] == c['learned']['diff_hash']
    assert c['baseline']['risk_index'] == 44
    assert c['learned']['risk_index'] == 79
    assert c['baseline']['memory_matches'] == []
    assert len(c['learned']['memory_matches']) == 1
    assert c['changes']['failed_remedies_recalled'] == 2
    assert c['learned']['memory_source'] == 'local'
    r = client.post('/api/reviews/' + c['learned']['id'] + '/validate', json={}, headers=auth)
    assert r.status_code == 200, r.text
    v = r.json()
    assert v['status'] == 'focused_checks_passed', v
    assert v['baseline']['exit_code'] == 1
    assert v['patched']['exit_code'] == 0
    assert v['patch_applied'] is True
    assert '-  "worker_concurrency": 8' in v['patch']
    assert '+  "worker_concurrency": 4' in v['patch']


def test_documentation_never_inherits_outage(client, auth, case):
    client.post('/api/demo/seed', json={}, headers=auth)
    case['diff'] = next(x['diff'] for x in SCENARIOS if x['id']=='docs')
    r = client.post('/api/reviews', json=case, headers=auth).json()
    assert r['risk_index'] == 0
    assert r['findings'] == []
    assert r['memory_matches'] == []
    assert r['memory_source'] == 'not_needed'
    assert len(r['rejected_memories']) == 3


def test_environment_and_service_scope(client, auth, case):
    client.post('/api/demo/seed', json={}, headers=auth)
    case['service']='unrelated-service'
    r=client.post('/api/reviews',json=case,headers=auth).json()
    assert r['memory_matches']==[]
    assert all('Different service' in m['reason'] for m in r['rejected_memories'])
    case['service']='atlas-inference';case['environment']='development'
    r=client.post('/api/reviews',json=case,headers=auth).json()
    assert r['memory_matches']==[]


def test_already_mitigated_change_is_recognized(client, auth, case):
    client.post('/api/demo/seed', json={}, headers=auth)
    case['diff']=next(x['diff'] for x in SCENARIOS if x['id']=='mitigated')
    r=client.post('/api/compare',json=case,headers=auth).json()
    assert r['learned']['risk_index'] < r['baseline']['risk_index']
    assert r['learned']['memory_matches'][0]['constraint_violated'] is False
    v=client.post('/api/reviews/'+r['learned']['id']+'/validate',json={},headers=auth).json()
    assert v['baseline']['exit_code']==0 and v['patched']['exit_code']==0


def test_intrinsic_migration_risk_without_memory(client,auth,case):
    case['diff']=next(x['diff'] for x in SCENARIOS if x['id']=='migration')
    r=client.post('/api/reviews',json=case,headers=auth).json()
    assert r['risk_index'] >= 75
    assert r['decision']=='block'
    assert not r['memory_matches']


def test_major_dependency_not_all_version_changes(client,auth,case):
    case['diff']=next(x['diff'] for x in SCENARIOS if x['id']=='dependency')
    r=client.post('/api/reviews',json=case,headers=auth).json()
    assert len(r['findings'])==1
    assert r['findings'][0]['package']=='numpy'


def test_malformed_and_arbitrary_execution_rejected(client,auth,case):
    for value in ['', 'numpy==2.0', '--- a/x\n+++ b/x\n@@ -1,5 +1,5 @@\n-old\n+new\n']:
        payload={**case,'diff':value}
        assert client.post('/api/reviews',json=payload,headers=auth).status_code==422
    r=client.post('/api/reviews',json={**case,'diff':case['diff'].replace('8','9')},headers=auth).json()
    assert client.post('/api/reviews/'+r['id']+'/validate',json={},headers=auth).status_code==422


def test_expired_and_tampered_sessions(client,auth,app):
    token=auth['Authorization'];tampered=token[:-1]+('a' if token[-1]!='a' else 'b')
    assert client.get('/api/bootstrap',headers={'Authorization':tampered}).status_code==401
    with app.state.store.connection() as c:c.execute('UPDATE sessions SET expires=?',(time.time()-5,))
    assert client.get('/api/bootstrap',headers=auth).status_code==401


def test_human_feedback_is_not_automatically_verified(client,auth,case):
    r=client.post('/api/reviews',json=case,headers=auth).json()
    payload={'decision':'accepted','outcome':'unknown','remedy':'Restart the workers','notes':'Not tested yet'}
    f=client.post('/api/reviews/'+r['id']+'/feedback',json=payload,headers=auth).json()
    assert f['incident']['verification']=='unverified'
    assert f['incident']['failed_fixes']==[]
    payload.update(outcome='failed')
    f=client.post('/api/reviews/'+r['id']+'/feedback',json=payload,headers=auth).json()
    assert f['incident']['verification']=='human_confirmed'
    assert f['incident']['failed_fixes']==['Restart the workers']
    later=client.post('/api/reviews',json=case,headers=auth).json()
    assert any(m['source']=='human_feedback' for m in later['memory_matches'])
    assert later['validation'] is None


def test_retired_lessons_do_not_influence_new_reviews(client,auth,case):
    client.post('/api/demo/seed',json={},headers=auth)
    inc=next(x for x in client.get('/api/bootstrap',headers=auth).json()['incidents'] if x['environment']=='production' and x['category']=='concurrency')
    r=client.post('/api/incidents/'+inc['id']+'/retire',json={'reason':'Hardware deployment changed'},headers=auth)
    assert r.status_code==200
    result=client.post('/api/reviews',json=case,headers=auth).json()
    assert not result['memory_matches']
    assert any('retired' in m['reason'] for m in result['rejected_memories'])


def test_supersession_is_scope_checked(client,auth):
    client.post('/api/demo/seed',json={},headers=auth)
    inc=next(x for x in client.get('/api/bootstrap',headers=auth).json()['incidents'] if x['environment']=='production' and x['category']=='concurrency')
    payload={k:inc[k] for k in ['title','service','environment','category','description','root_cause','prevention','failed_fixes','max_workers','synthetic']}
    payload.update(title='Updated capacity for the new shared GPU deployment',verification='human_confirmed',supersedes=inc['id'],max_workers=6)
    r=client.post('/api/incidents',json={**payload,'service':'different-service'},headers=auth)
    assert r.status_code==422
    r=client.post('/api/incidents',json=payload,headers=auth)
    assert r.status_code==200
    old=next(x for x in client.get('/api/bootstrap',headers=auth).json()['incidents'] if x['id']==inc['id'])
    assert old['status']=='superseded'
    assert old['superseded_by']==r.json()['id']


def test_cloud_failure_never_becomes_fake_success(app,client,auth,case):
    wid=client.get('/api/bootstrap',headers=auth).json()['workspace']
    app.state.providers.runtime[wid]={'hindsight_key':'test-token','groq_key':'','groq_model':'test'}
    app.state.providers.transport=httpx.MockTransport(lambda r:httpx.Response(503,json={'error':'unavailable'}))
    client.post('/api/demo/seed',json={},headers=auth)
    incidents=client.get('/api/bootstrap',headers=auth).json()['incidents']
    assert all(m['sync']['status']=='error' for m in incidents)
    r=client.post('/api/reviews',json=case,headers=auth).json()
    assert r['memory_source']=='unavailable'
    assert not r['memory_matches']
    assert r['risk_index']==r['base_risk']
    assert r['provider_state']['recall']['status']=='error'


def test_real_hindsight_contract_with_mock_transport(app,client,auth,case):
    wid=client.get('/api/bootstrap',headers=auth).json()['workspace']
    app.state.providers.runtime[wid]={'hindsight_key':'test-token','groq_key':'test-groq','groq_model':'test-model'}
    requests=[]
    incident_ids=[]
    def transport(request):
        payload=json.loads(request.content or b'{}');requests.append((str(request.url),payload,request.headers))
        if request.url.path.endswith('/memories'):
            item=payload['items'][0];incident_ids.append(item['document_id'])
            assert payload['async'] is True
            assert 'service:atlas-inference' in item['tags']
            return httpx.Response(200,json={'success':True,'bank_id':'mock','items_count':1,'async':True,'operation_id':'operation-test'})
        if request.url.path.endswith('/recall'):
            docs=app.state.store.list('incidents',wid)
            target=next((x for x in docs if x['category']=='concurrency' and x['environment']=='production'),None)
            return httpx.Response(200,json={'results':[] if not target else [{'id':'cloud-fact-1','document_id':target['id'],'text':'The atlas production worker policy is four.'}]})
        if request.url.path.endswith('/reflect'):
            assert payload['tags_match']=='all_strict'
            return httpx.Response(200,json={'text':'The current worker change exceeds the recorded fixture bound.','based_on':{'memories':[{'id':'cloud-fact-1'}]}})
        if request.url.path.endswith('/completions'):
            return httpx.Response(200,json={'choices':[{'message':{'content':json.dumps({'summary':'Evidence shows a worker policy violation.','next_steps':['Apply the focused configuration guard.'],'limitations':'Not production validation.'})}}]})
        return httpx.Response(200,json={'items':[]})
    app.state.providers.transport=httpx.MockTransport(transport)
    client.post('/api/demo/seed',json={},headers=auth)
    incidents=client.get('/api/bootstrap',headers=auth).json()['incidents']
    assert all(x['sync']['status']=='accepted' for x in incidents)
    r=client.post('/api/reviews',json={**case,'use_ai':True},headers=auth)
    assert r.status_code==200,r.text
    r=r.json()
    assert r['memory_source']=='hindsight'
    assert r['memory_matches'][0]['provider_facts'][0]['id']=='cloud-fact-1'
    assert r['risk_index']==79
    assert r['reflection']['status']=='completed'
    assert r['narrative']['status']=='completed'
    recall=next(p for u,p,h in requests if u.endswith('/recall'))
    assert recall['tags_match']=='all_strict'
    assert recall['tags']==['service:atlas-inference','environment:production']
    assert not any('test-token' in json.dumps(p) for u,p,h in requests)


def test_persistence_reopen(client,auth,case,app):
    client.post('/api/demo/seed',json={},headers=auth)
    client.post('/api/reviews',json=case,headers=auth)
    directory=app.state.store.path.parent
    reopened=TestClient(create_app(directory, Providers()))
    r=reopened.get('/api/bootstrap',headers=auth)
    assert r.status_code==200
    assert r.json()['stats']['incidents']==3
    assert r.json()['stats']['reviews']==1


def test_redaction_and_request_limits(client,auth):
    secret='gsk_'+'a'*40
    assert secret not in redact('key is '+secret)
    assert 'hunter22' not in redact('password = "hunter22"')
    assert client.post('/api/incidents',content='x'*150001,headers={**auth,'content-type':'application/json'}).status_code==413
    assert client.post('/api/github/import',json={'url':'http://127.0.0.1:8000/private'},headers=auth).status_code==422


def test_incomplete_context_never_returns_pass(client,auth,case):
    case.update(diff=next(x['diff'] for x in SCENARIOS if x['id']=='docs'),context_incomplete=True)
    assert client.post('/api/reviews',json=case,headers=auth).json()['decision']=='needs_context'


def test_draft_requires_provider_and_never_retains(client,auth):
    payload={'logs':'2026-11-10 worker failed to allocate memory after repeated restarts.', 'service':'atlas-inference','environment':'production'}
    r=client.post('/api/incidents/draft',json=payload,headers=auth)
    assert r.status_code==503
    assert client.get('/api/bootstrap',headers=auth).json()['stats']['incidents']==0


def test_log_draft_is_unverified_and_human_approved(app,client,auth):
    wid=client.get('/api/bootstrap',headers=auth).json()['workspace']
    app.state.providers.runtime[wid]={'hindsight_key':'','groq_key':'mock','groq_model':'mock'}
    def transport(request):
        payload=json.loads(request.content)
        assert '[REDACTED_SECRET]' in payload['messages'][1]['content']
        return httpx.Response(200,json={'choices':[{'message':{'content':json.dumps({'title':'Possible capacity regression in inference workers','description':'Logs show repeated allocation failures after the worker configuration changed.','root_cause':'Model replicas may have exceeded the allocation.','prevention':'Investigate deployment capacity before setting a worker bound.','category':'concurrency','failed_fixes':[]})}}]})
    app.state.providers.transport=httpx.MockTransport(transport)
    r=client.post('/api/incidents/draft',json={'logs':'worker allocation failed; debug key gsk_'+'a'*40},headers=auth)
    assert r.status_code==200,r.text
    d=r.json()
    assert d['verification']=='unverified'
    assert d['max_workers'] is None
    assert d['root_cause'].startswith('Unverified hypothesis:')
    assert client.get('/api/bootstrap',headers=auth).json()['stats']['incidents']==0


def test_connection_status_is_not_fake_connected(client,auth):
    r=client.post('/api/connections/test',json={},headers=auth).json()
    assert r['hindsight']['status']=='not_configured'
    assert r['groq']['status']=='not_configured'


def test_unknown_fields_and_wrong_enums_rejected(client,auth,case):
    assert client.post('/api/reviews',json={**case,'scenario_id':'force-high-risk'},headers=auth).status_code==422
    assert client.post('/api/reviews',json={**case,'environment':'arbitrary'},headers=auth).status_code==422


def test_secret_redacted_in_persisted_diff_and_export(client,auth,case):
    from guardian.fixtures import diff
    secret='gsk_'+'a'*40
    case['diff']=diff('config.py','API_KEY = ""\n',f'API_KEY = "{secret}"\n')
    r=client.post('/api/reviews',json=case,headers=auth)
    assert r.status_code==200,r.text
    result=r.json()
    assert result['findings'][0]['category']=='secret_drift'
    assert secret not in json.dumps(result)
    assert secret not in client.get('/api/export',headers=auth).text
    assert '[REDACTED_SECRET]' in result['diff']


def test_custom_submitted_value_not_overridden_by_demo(client,auth,case):
    client.post('/api/demo/seed',json={},headers=auth)
    case['diff']=case['diff'].replace('"worker_concurrency": 8','"worker_concurrency": 42')
    r=client.post('/api/reviews',json=case,headers=auth).json()
    assert r['facts']['workers']==42
    assert r['findings'][0]['current_value']==42
    assert '42' in r['memory_matches'][0]['applicability']


def test_retired_lesson_cannot_validate_old_run(client,auth,case):
    client.post('/api/demo/seed',json={},headers=auth)
    r=client.post('/api/reviews',json=case,headers=auth).json()
    lesson=r['memory_matches'][0]
    client.post('/api/incidents/'+lesson['id']+'/retire',json={'reason':'Deployment allocation changed'},headers=auth)
    assert client.post('/api/reviews/'+r['id']+'/validate',json={},headers=auth).status_code==422


def test_successful_empty_cloud_recall_no_local_substitution(app,client,auth,case):
    client.post('/api/demo/seed',json={},headers=auth)
    wid=client.get('/api/bootstrap',headers=auth).json()['workspace']
    app.state.providers.runtime[wid]={'hindsight_key':'mock','groq_key':'','groq_model':'mock'}
    app.state.providers.transport=httpx.MockTransport(lambda request:httpx.Response(200,json={'results':[]}))
    r=client.post('/api/reviews',json=case,headers=auth).json()
    assert r['memory_source']=='hindsight'
    assert r['memory_matches']==[]
    assert r['risk_index']==44
    assert r['provider_state']['recall']['facts_returned']==0


def test_expensive_request_budget(client,auth,case):
    for _ in range(12):
        r=client.post('/api/reviews',json=case,headers=auth)
        assert r.status_code==200
    r=client.post('/api/reviews',json=case,headers=auth)
    assert r.status_code==429
    assert r.headers['retry-after']=='60'


def test_incident_secret_redaction(client,auth):
    payload={'title':'Credential appeared in deployment logs','service':'atlas-inference','environment':'production','category':'secret_drift','description':'Debug logs included a credential: gsk_'+'b'*40,'root_cause':'Debug output contained a literal credential.','prevention':'Rotate the credential and remove literal secrets.','verification':'human_confirmed'}
    r=client.post('/api/incidents',json=payload,headers=auth)
    assert r.status_code==200
    assert 'gsk_'+'b'*40 not in r.text
    assert '[REDACTED_SECRET]' in r.text


def test_quoted_credential_redaction_inside_incident_and_title(client,auth,case):
    payload={'title':'Human-confirmed deployment issue','description':'The log printed password = "not-a-real-secret" during diagnostics.','root_cause':'Debug logging exposed a literal credential.','prevention':'Remove debug logs and rotate credentials.'}
    r=client.post('/api/incidents',json=payload,headers=auth)
    assert r.status_code==200
    assert 'not-a-real-secret' not in r.text
    case['title']='Review gsk_'+'c'*40
    result=client.post('/api/reviews',json=case,headers=auth).json()
    assert 'gsk_'+'c'*40 not in json.dumps(result)
    assert 'gsk_'+'c'*40 not in client.get('/api/export',headers=auth).text
