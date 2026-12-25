from fastapi.testclient import TestClient

import web_api
from models import RAGResponse


class FakeAssistant:
    def ask(self, question):
        return RAGResponse(
            question=question,
            answer="Check belt tracking and roller alignment.",
            supported=True,
            sources=["troubleshooting_guide.txt"],
            retrieved_chunks=[],
        )


def test_web_api_returns_answer_and_retrieval_metadata(monkeypatch):
    monkeypatch.setattr(web_api, "build_assistant", lambda: (FakeAssistant(), 8))

    with TestClient(web_api.app) as client:
        response = client.post(
            "/ask",
            json={"question": "  What should I check on the conveyor?  "},
        )

    assert response.status_code == 200
    assert response.json()["question"] == "What should I check on the conveyor?"
    assert response.json()["supported"] is True
    assert response.json()["sources"] == ["troubleshooting_guide.txt"]


def test_web_api_rejects_empty_question():
    with TestClient(web_api.app) as client:
        response = client.post("/ask", json={"question": "  "})

    assert response.status_code == 422
