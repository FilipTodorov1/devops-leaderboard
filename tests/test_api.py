import fakeredis
import pytest
from fastapi.testclient import TestClient

from app.main import app, get_redis


@pytest.fixture
def client():
    fake = fakeredis.FakeRedis(decode_responses=True)
    app.dependency_overrides[get_redis] = lambda: fake
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_info_reports_version_and_host(client):
    body = client.get("/").json()
    assert body["service"] == "leaderboard"
    assert "version" in body and "host" in body


def test_healthz(client):
    assert client.get("/healthz").json() == {"status": "ok"}


def test_readyz_ok(client):
    assert client.get("/readyz").status_code == 200


def test_readyz_fails_when_redis_is_down():
    server = fakeredis.FakeServer()
    server.connected = False
    app.dependency_overrides[get_redis] = lambda: fakeredis.FakeRedis(server=server)
    try:
        assert TestClient(app).get("/readyz").status_code == 503
    finally:
        app.dependency_overrides.clear()


def test_submit_and_rank(client):
    client.post("/scores", json={"player": "ana", "score": 50})
    client.post("/scores", json={"player": "boris", "score": 80})
    res = client.post("/scores", json={"player": "filip", "score": 65})
    assert res.status_code == 201
    assert res.json() == {"player": "filip", "score": 65, "rank": 2}

    board = client.get("/leaderboard").json()
    assert [row["player"] for row in board] == ["boris", "filip", "ana"]


def test_only_best_score_is_kept(client):
    client.post("/scores", json={"player": "ana", "score": 90})
    res = client.post("/scores", json={"player": "ana", "score": 10})
    assert res.json()["score"] == 90


def test_leaderboard_limit(client):
    for i in range(5):
        client.post("/scores", json={"player": f"p{i}", "score": i})
    assert len(client.get("/leaderboard?limit=3").json()) == 3


def test_unknown_player_is_404(client):
    assert client.get("/players/ghost").status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"player": "", "score": 1},
        {"player": "bad name!", "score": 1},
        {"player": "ana", "score": -5},
        {"player": "ana"},
    ],
)
def test_invalid_input_is_422(client, payload):
    assert client.post("/scores", json=payload).status_code == 422
