from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['service'] == 'acenvers-ai'


def test_chat_fails_closed_without_evidence() -> None:
    response = client.post('/v1/chat', json={'message': 'What is my security posture?'})
    assert response.status_code == 200
    body = response.json()
    assert body['confidence'] == 0.0
    assert body['evidence'] == []
    assert body['action_allowed'] is False
    assert body['freshness'] == 'unavailable'
    assert 'evidence' in body['answer'].lower()
