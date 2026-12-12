"""Time-boxed upgrade regressions: new features may not weaken the original boundaries."""
import importlib.util
import io
import json
from pathlib import Path
import pytest
from guardian.detectors import parse_diff, detect
from guardian.fixtures import SCENARIOS, diff
from guardian.reporting import release_gate, review_markdown


def signals(path, before, after):
    return detect(parse_diff(diff(path, before, after)))[0]


@pytest.mark.parametrize('ident,category', [('secret-reference','secret_drift'),('pydantic','dependency'),('column-drop','migration'),('root-container','permissions')])
def test_new_scenarios_are_real_inputs(client,auth,case,ident,category):
    sample=next(s for s in SCENARIOS if s['id']==ident)
    r=client.post('/api/reviews',headers=auth,json={**case,'diff':sample['diff']})
    assert r.status_code==200,r.text
    run=r.json()
    assert any(f['category']==category for f in run['findings'])
    assert run['validation'] is None
    assert run['change_intelligence']['finding_count']==len(run['findings'])
    assert run['release_gate']['exit_code'] in (1,2)


@pytest.mark.parametrize('path',['docs/check.py','src/readme_loader.py','documentation/migrations/drop.sql'])
def test_executable_files_are_not_hidden_by_docs_names(path):
    assert any(f['category']=='migration' for f in signals(path,'SELECT 1;\n','DROP TABLE customers;\n'))


def test_secret_reference_is_uncertainty_not_missing_secret_claim():
    rows=signals('app.py','import os\n','import os\nTOKEN = os.getenv("REDIS_AUTH_TOKEN")\n')
    finding=next(f for f in rows if f['category']=='secret_drift')
    assert 'does not prove' in finding['detail']
    assert finding['config_key']=='REDIS_AUTH_TOKEN'


def test_secret_binding_visible_in_same_diff_is_accounted_for():
    patch=diff('app.py','import os\n','import os\nTOKEN = os.getenv("REDIS_AUTH_TOKEN")\n')
    patch+=diff('deploy/app.yaml','env: []\n','env:\n  - name: REDIS_AUTH_TOKEN\n    valueFrom: secretKeyRef\n')
    assert not [f for f in detect(parse_diff(patch))[0] if f['title']=='New secret reference needs deployment evidence']


@pytest.mark.parametrize('path,before,after',[
    ('Dockerfile','USER root\n','USER appuser\n'),
    ('requirements.txt','numpy==2.1.0\n','numpy==1.26.4\n'),
    ('app.py','import os\n','# REDIS_AUTH_TOKEN = os.getenv("REDIS_AUTH_TOKEN")\n'),
])
def test_removed_and_commented_text_does_not_create_new_root_or_secret_findings(path,before,after):
    rows=signals(path,before,after)
    assert not [f for f in rows if f['category'] in {'permissions','secret_drift'}]


def test_pydantic_does_not_inherit_numpy_lesson(client,auth,case):
    client.post('/api/demo/seed',headers=auth,json={})
    patch=next(s['diff'] for s in SCENARIOS if s['id']=='pydantic')
    run=client.post('/api/reviews',headers=auth,json={**case,'diff':patch}).json()
    assert not run['memory_matches']
    assert any('Different dependency' in m['reason'] for m in run['rejected_memories'])
    assert 'BaseSettings' in run['findings'][0]['detail']


def test_markdown_report_is_authenticated_and_workspace_scoped(client,auth,case):
    run=client.post('/api/reviews',headers=auth,json=case).json()
    url='/api/reviews/'+run['id']+'/report'
    assert client.get(url).status_code==401
    other={'Authorization':'Bearer '+client.post('/api/auth/session',json={}).json()['token']}
    assert client.get(url,headers=other).status_code==404
    r=client.get(url,headers=auth)
    assert r.status_code==200
    assert 'text/markdown' in r.headers['content-type']
    assert run['diff_hash'] in r.text
    assert 'No regression check was run' in r.text
    assert 'not an outage probability' in r.text
    assert r.headers['cache-control']=='no-store'


def test_report_shows_actual_before_after_not_blanket_safe(client,auth,case):
    client.post('/api/demo/seed',headers=auth,json={})
    run=client.post('/api/reviews',headers=auth,json=case).json()
    client.post('/api/reviews/'+run['id']+'/validate',headers=auth,json={})
    report=client.get('/api/reviews/'+run['id']+'/report',headers=auth).text
    assert 'Baseline exit: 1' in report and 'Patched exit: 0' in report
    assert 'synthetic demonstration fixture' in report
    assert 'production-safety' not in report or 'not' in report
    assert 'VERIFIED_SAFE' not in report


@pytest.mark.parametrize('updates,status,code',[
    ({'decision':'block'},'hold',1),
    ({'decision':'pass'},'pass',0),
    ({'decision':'pass','context_incomplete':True},'needs_review',2),
    ({'decision':'pass','memory_enabled':True,'memory_source':'unavailable'},'needs_review',2),
    ({'decision':'review'},'needs_review',2),
    ({'decision':'needs_context'},'needs_review',2),
])
def test_ci_gate_never_turns_incomplete_or_failed_recall_into_clean_pass(updates,status,code):
    gate=release_gate(updates)
    assert (gate['status'],gate['exit_code'])==(status,code)


def test_legacy_review_can_still_export(client,auth,case,app):
    run=client.post('/api/reviews',headers=auth,json=case).json()
    wid=client.get('/api/bootstrap',headers=auth).json()['workspace']
    run.pop('change_intelligence');run.pop('release_gate')
    app.state.store.save('runs',wid,run)
    assert client.get('/api/reviews/'+run['id']+'/report',headers=auth).status_code==200


def test_arbitrary_broken_patch_is_not_marked_safe(client,auth,case):
    patch=diff('bad.py','x=1\n','def broken(\n')
    run=client.post('/api/reviews',headers=auth,json={**case,'diff':patch}).json()
    r=client.post('/api/reviews/'+run['id']+'/validate',headers=auth,json={})
    assert r.status_code==422
    assert 'trusted' in r.text


def load_cli():
    spec=importlib.util.spec_from_file_location('guardian_preflight',Path(__file__).resolve().parents[1]/'scripts/preflight.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('url',['http://example.com','https://user:password@example.com','file:///etc/passwd','https://example.com/?token=bad'])
def test_cli_rejects_insecure_or_credential_bearing_remote_urls(url):
    with pytest.raises(ValueError):load_cli().validate_server(url)


def test_cli_missing_token_returns_nonzero(monkeypatch,tmp_path):
    monkeypatch.delenv('GUARDIAN_SESSION_TOKEN',raising=False)
    assert load_cli().main(['--diff',str(tmp_path/'diff'),'--service','atlas-inference'])==2


@pytest.mark.parametrize('status,code',[('pass',0),('hold',1),('needs_review',2)])
def test_cli_exports_evidence_and_obeys_gate(monkeypatch,tmp_path,status,code):
    cli=load_cli();monkeypatch.setenv('GUARDIAN_SESSION_TOKEN','test-workspace-token')
    path=tmp_path/'input.diff';path.write_text(next(s['diff'] for s in SCENARIOS if s['id']=='concurrency'))
    calls=[]
    class Client:
        def open(self,request,timeout):
            calls.append(request)
            if request.data:
                body=json.loads(request.data);assert body['memory_enabled'] is True and body['use_ai'] is False
                data=json.dumps({'id':'run-test','risk_index':44,'memory_source':'local','release_gate':{'status':status,'exit_code':code}}).encode()
            else:data=b'# An evidence-bound report'
            return io.BytesIO(data)
    monkeypatch.setattr(cli,'build_opener',lambda *args:Client())
    output=tmp_path/'result'
    assert cli.main(['--diff',str(path),'--service','atlas-inference','--output',str(output)])==code
    assert output.with_suffix('.json').exists() and output.with_suffix('.md').exists()
    assert all('test-workspace-token' not in p.read_text() for p in [output.with_suffix('.json'),output.with_suffix('.md')])
    assert len(calls)==2


def test_cli_never_redirects_workspace_credentials():
    assert load_cli().NoRedirect().redirect_request(None,None,302,'',{},'https://other.example') is None


@pytest.mark.parametrize('value',[
    'diff --git a/x.bin b/x.bin\nBinary files a/x.bin and b/x.bin differ\n',
    'diff --git a/script b/script\nold mode 100644\nnew mode 100755\n',
    'diff --cc merge.py\n',
])
def test_cli_marks_nontext_or_partial_file_context_incomplete(value):
    assert load_cli().incomplete_diff(value) is True


def test_cli_complete_unified_diff_has_no_omission_marker():
    assert load_cli().incomplete_diff(SCENARIOS[0]['diff']) is False
