from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app import kafka_rehearsal


@pytest.fixture
def client(tmp_path, monkeypatch):
    keys = ['KAFKA-1', 'KAFKA-2', 'KAFKA-3']
    rows = [(key, '시험 업무', 'In Progress', '', '') for key in keys]
    monkeypatch.setattr(kafka_rehearsal, 'public_kafka', lambda: ({'blocks':['시험 정책'], 'version':1}, rows))
    app = FastAPI()
    kafka_rehearsal.mount_kafka_rehearsal(app, tmp_path, 8118)
    origin = 'http://127.0.0.1:8118'
    return TestClient(app, base_url=origin, client=('127.0.0.1', 1234), headers={'origin':origin})


def test_batch_approval_is_atomic_and_cannot_be_replayed(client):
    keys = ['KAFKA-1', 'KAFKA-2']
    plans = '/live/kafka/plans'
    batch = '/live/kafka/batch/approve?id=1&id=2'
    for key in keys:
        assert client.post(plans, params={'key':key}).status_code == 200
    assert client.post(batch).status_code == 200
    approved = [client.get(f'{plans}/{i}').text for i in (1, 2)]
    assert all('현재 모의 담당자: 모의 운영자 A' in page for page in approved)
    assert client.post(batch).status_code == 409
    assert [client.get(f'{plans}/{i}').text for i in (1, 2)] == approved

    assert client.post(f'{plans}/1/restore').status_code == 200
    first_restored = client.get(f'{plans}/1').text
    assert client.post('/live/kafka/batch/1/restore').status_code == 409
    assert client.get(f'{plans}/1').text == first_restored
    assert client.get(f'{plans}/2').text == approved[1]
    assert client.post(plans, params={'key':keys[0]}).status_code == 200
    pending = client.get(f'{plans}/3').text
    assert client.post('/live/kafka/batch/approve?id=3&id=2').status_code == 409
    assert client.get(f'{plans}/3').text == pending
    assert client.get(f'{plans}/2').text == approved[1]

    assert client.post(f'{plans}/2/restore').status_code == 200
    assert client.post(plans, params={'key':keys[1]}).status_code == 200
    assert client.post('/live/kafka/batch/approve?id=3&id=4').status_code == 200
    assert '두 건 복구 완료' in client.post('/live/kafka/batch/2/restore').text
    restored = [client.get(f'{plans}/{i}').text for i in (3, 4)]
    assert all('현재 모의 담당자: 미지정' in page for page in restored)
    assert client.post('/live/kafka/batch/2/restore').status_code == 409
    assert [client.get(f'{plans}/{i}').text for i in (3, 4)] == restored


def test_overlapping_recovery_preserves_other_plan(client):
    plans = '/live/kafka/plans'
    for i in (1, 2, 3):
        assert client.post(plans, params={'key':f'KAFKA-{i}'}).is_success
        assert client.post(f'{plans}/{i}/approve').is_success
    before_c = client.get(f'{plans}/3').text
    ab = '/live/kafka/recovery?id=1&id=2'
    bc = '/live/kafka/recovery?id=2&id=3'
    for url in (ab, bc):
        assert '두 건 함께 복구' in client.get(url).text
    assert '두 건 복구 완료' in client.post(ab).text
    before_b = client.get(f'{plans}/2').text
    assert client.post(bc).status_code == 409
    assert client.get(f'{plans}/3').text == before_c
    assert client.get(f'{plans}/2').text == before_b
