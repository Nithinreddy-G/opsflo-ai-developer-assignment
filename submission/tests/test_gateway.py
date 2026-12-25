import sys
from pathlib import Path

from fastapi.responses import Response
from fastapi.testclient import TestClient


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local_backend"))
import gateway


def test_gateway_rejects_requests_without_api_token(monkeypatch):
    monkeypatch.delenv("OPSFLO_API_TOKEN", raising=False)

    response = TestClient(gateway.app).post(
        "/task1/classify",
        json={"complaint": "Motor wiring is damaged"},
    )

    assert response.status_code == 503


def test_gateway_rejects_invalid_api_token(monkeypatch):
    monkeypatch.setenv("OPSFLO_API_TOKEN", "expected-token")

    response = TestClient(gateway.app).post(
        "/task1/classify",
        headers={"Authorization": "Bearer incorrect-token"},
        json={"complaint": "Motor wiring is damaged"},
    )

    assert response.status_code == 401


def test_gateway_forwards_authenticated_request(monkeypatch):
    monkeypatch.setenv("OPSFLO_API_TOKEN", "expected-token")
    gateway.recent_requests.clear()

    async def fake_forward(worker_url, path, body=None):
        assert worker_url == gateway.TASK1_URL
        assert path == "/classify"
        assert body == {"complaint": "Motor wiring is damaged"}
        return Response('{"category":"Electrical"}', media_type="application/json")

    monkeypatch.setattr(gateway, "forward", fake_forward)

    response = TestClient(gateway.app).post(
        "/task1/classify",
        headers={"Authorization": "Bearer expected-token"},
        json={"complaint": "Motor wiring is damaged"},
    )

    assert response.status_code == 200
    assert response.json()["category"] == "Electrical"
