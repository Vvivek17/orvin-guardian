import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import pytest
from fastapi.testclient import TestClient
from guardian import config
from guardian.main import create_app
from guardian.providers import Providers

@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'HINDSIGHT_KEY', '')
    monkeypatch.setattr(config, 'GROQ_KEY', '')
    monkeypatch.setattr(config, 'HINDSIGHT_URL', 'https://api.hindsight.vectorize.io')
    monkeypatch.setattr(config, 'PASSWORD', '')
    return create_app(tmp_path, Providers())

@pytest.fixture
def client(app):
    return TestClient(app)

@pytest.fixture
def auth(client):
    r = client.post('/api/auth/session', json={})
    assert r.status_code == 200
    return {'Authorization':'Bearer ' + r.json()['token']}

@pytest.fixture
def case(client, auth):
    data = client.get('/api/bootstrap', headers=auth).json()
    sample = data['scenarios'][0]
    return dict(title=sample['title'], diff=sample['diff'], service=sample['service'], environment='production', use_ai=False)
