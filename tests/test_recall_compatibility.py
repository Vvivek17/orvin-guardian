"""Regression coverage for legal null fields returned by live Hindsight recall."""
import json
import httpx
from guardian.engine import Engine


def configure(app, client, auth):
    wid=client.get('/api/bootstrap',headers=auth).json()['workspace']
    app.state.providers.runtime[wid]={'hindsight_key':'mock','groq_key':'','groq_model':'mock'}
    return wid


def test_null_observation_fields_are_not_a_crash():
    facts=[{'id':'observation-1','text':'A service has a deployment constraint.','document_id':None,'metadata':None,'context':None}]
    assert Engine.map_facts(facts)=={}


def test_mixed_null_observation_and_linked_fact():
    ident='inc-11111111-2222-4333-8444-555555555555'
    facts=[{'id':'obs','text':'Aggregate knowledge','context':None,'document_id':None,'metadata':None}, {'id':'fact','text':'A bound was recorded.','context':None,'document_id':ident,'metadata':None}]
    mapped=Engine.map_facts(facts)
    assert list(mapped)==[ident]
    assert [f['id'] for f in mapped[ident]]==['fact']


def test_live_shaped_recall_verifies_without_null_failure(app,client,auth):
    client.post('/api/demo/seed',json={},headers=auth)
    wid=configure(app,client,auth)
    incident=next(x for x in app.state.store.list('incidents',wid) if x['category']=='concurrency' and x['environment']=='production')
    def transport(request):
        assert request.url.path.endswith('/recall')
        return httpx.Response(200,json={'results':[{'id':'observation','text':'Consolidated observation','context':None,'document_id':None,'metadata':None,'chunk_id':None,'source_fact_ids':['source-1']}], 'source_facts':{'source-1':{'id':'source-1','text':'Four workers is the fixture policy.','context':None,'metadata':{'incident_id':incident['id']},'document_id':incident['id'],'chunk_id':'chunk-1'}}, 'chunks':{'chunk-1':{'id':'chunk-1','text':'Original source content','chunk_index':0}}})
    app.state.providers.transport=httpx.MockTransport(transport)
    r=client.post('/api/incidents/'+incident['id']+'/verify',json={},headers=auth)
    assert r.status_code==200,r.text
    assert r.json()['sync']['status']=='confirmed'
    assert r.json()['sync']['fact_ids']==['source-1']


def test_null_only_unlinked_recall_never_confirms(app,client,auth):
    client.post('/api/demo/seed',json={},headers=auth)
    wid=configure(app,client,auth)
    incident=app.state.store.list('incidents',wid)[0]
    app.state.providers.transport=httpx.MockTransport(lambda r:httpx.Response(200,json={'results':[{'id':'obs','text':'Generic service knowledge','context':None,'document_id':None,'metadata':None,'chunk_id':None}],'chunks':None,'source_facts':None}))
    r=client.post('/api/incidents/'+incident['id']+'/verify',json={},headers=auth)
    assert r.status_code==200,r.text
    assert r.json()['sync']['status']!='confirmed'
    assert not r.json()['sync'].get('fact_ids')


def test_review_mixed_nullable_results_uses_actual_sources(app,client,auth,case):
    client.post('/api/demo/seed',json={},headers=auth)
    wid=configure(app,client,auth)
    incident=next(x for x in app.state.store.list('incidents',wid) if x['category']=='concurrency' and x['environment']=='production')
    payload={'results':[{'id':'obs','text':'Aggregate lesson','context':None,'document_id':None,'metadata':None,'chunk_id':None},{'id':'source','text':'Original worker constraint','document_id':incident['id'],'metadata':None,'context':None,'chunk_id':None}], 'source_facts':None,'chunks':None}
    app.state.providers.transport=httpx.MockTransport(lambda r:httpx.Response(200,json=payload))
    r=client.post('/api/reviews',json=case,headers=auth)
    assert r.status_code==200,r.text
    assert r.json()['memory_source']=='hindsight'
    assert r.json()['risk_index']==79
    assert [m['id'] for m in r.json()['memory_matches']]==[incident['id']]


def test_connection_checks_selected_groq_model(app,client,auth):
    wid=client.get('/api/bootstrap',headers=auth).json()['workspace']
    app.state.providers.runtime[wid]={'hindsight_key':'','groq_key':'mock','groq_model':'unavailable-model'}
    app.state.providers.transport=httpx.MockTransport(lambda r:httpx.Response(200,json={'data':[{'id':'available-model'}]}))
    r=client.post('/api/connections/test',json={},headers=auth)
    assert r.status_code==200
    assert r.json()['groq']['status']=='model_unavailable'
    assert 'unavailable-model' in r.json()['groq']['message']
