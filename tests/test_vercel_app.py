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
