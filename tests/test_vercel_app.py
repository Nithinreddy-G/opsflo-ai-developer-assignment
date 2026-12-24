import sys
from pathlib import Path

from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "deployment" / "vercel-app"),
)
import app


def test_homepage_serves_web_interface():
    response = TestClient(app.app).get("/")

    assert response.status_code == 200
    assert "OpsFlo Maintenance AI" in response.text
    assert "/api/task1/classify" in response.text


def test_api_reports_missing_backend_configuration(monkeypatch):
    monkeypatch.delenv("OPSFLO_BACKEND_URL", raising=False)
    monkeypatch.delenv("OPSFLO_API_TOKEN", raising=False)

    response = TestClient(app.app).get("/api/health")

    assert response.status_code == 503
    assert "backend is not configured" in response.json()["detail"]


def test_non_json_backend_response_reports_status_and_content_type(monkeypatch):
    monkeypatch.setenv("OPSFLO_BACKEND_URL", "https://backend.example")
    monkeypatch.setenv("OPSFLO_API_TOKEN", "test-token")

    class FakeResponse:
        status_code = 502
        headers = {"content-type": "text/html"}

        @staticmethod
        def json():
            raise ValueError("not JSON")

    class FakeAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def request(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr(app.httpx, "AsyncClient", lambda **kwargs: FakeAsyncClient())

    response = TestClient(app.app).get("/api/health")

    assert response.status_code == 502
    assert "HTTP 502" in response.json()["detail"]
    assert "content-type text/html" in response.json()["detail"]


def test_task_routes_forward_validated_payloads(monkeypatch):
    calls = []

    async def fake_forward(path, payload=None):
        calls.append((path, payload))
        return JSONResponse({"ok": True})

    monkeypatch.setattr(app, "forward_to_backend", fake_forward)
    client = TestClient(app.app)

    classify_response = client.post(
        "/api/task1/classify",
        json={"complaint": "Motor wiring is damaged"},
    )
    ask_response = client.post(
        "/api/task4/ask",
        json={"question": "What is the safe inspection procedure?"},
    )

    assert classify_response.status_code == 200
    assert ask_response.status_code == 200
    assert calls == [
        ("/task1/classify", {"complaint": "Motor wiring is damaged"}),
        ("/task4/ask", {"question": "What is the safe inspection procedure?"}),
    ]
