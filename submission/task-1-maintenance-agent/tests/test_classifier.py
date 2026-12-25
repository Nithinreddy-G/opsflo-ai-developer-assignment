from types import SimpleNamespace

import httpx
import ollama
import pytest

from classifier import (
    LLMClassificationError,
    MaintenanceClassifier,
    OllamaModelNotFoundError,
)


class FakeClient:
    def __init__(self, content=None, error=None):
        self.content = content
        self.error = error
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(
            message=SimpleNamespace(content=self.content)
        )


def test_classifier_returns_valid_structured_result():
    fake_client = FakeClient('{"category":"Mechanical","priority":"Medium"}')
    classifier = MaintenanceClassifier(
        model="llama3.2:3b",
        client=fake_client,
    )

    result = classifier.classify("The conveyor belt is making noise")

    assert result.category.value == "Mechanical"
    assert result.priority.value == "Medium"
    assert result.complaint == "The conveyor belt is making noise"
    call = fake_client.calls[0]
    assert call["model"] == "llama3.2:3b"
    assert call["format"]["$defs"]["IssueCategory"]["enum"] == [
        "Electrical",
        "Mechanical",
        "Sensor",
        "Unknown",
    ]
    assert call["format"]["$defs"]["Priority"]["enum"] == [
        "Low",
        "Medium",
        "High",
    ]
    assert call["format"]["additionalProperties"] is False


def test_classifier_rejects_invalid_llm_category():
    classifier = MaintenanceClassifier(
        client=FakeClient('{"category":"Hydraulic","priority":"Medium"}')
    )

    with pytest.raises(LLMClassificationError, match="invalid classification data"):
        classifier.classify("A hydraulic hose is leaking")


def test_classifier_rejects_invalid_llm_priority():
    classifier = MaintenanceClassifier(
        client=FakeClient('{"category":"Unknown","priority":"Critical"}')
    )

    with pytest.raises(LLMClassificationError, match="invalid classification data"):
        classifier.classify("Something is wrong")


def test_classifier_rejects_invalid_llm_json():
    classifier = MaintenanceClassifier(client=FakeClient("not json"))

    with pytest.raises(LLMClassificationError, match="invalid JSON"):
        classifier.classify("A motor is failing")


@pytest.mark.parametrize("complaint", ["", "   ", None])
def test_classifier_rejects_blank_complaint(complaint):
    classifier = MaintenanceClassifier(
        client=FakeClient('{"category":"Unknown","priority":"Low"}')
    )

    with pytest.raises(ValueError):
        classifier.classify(complaint)


def test_classifier_rejects_short_complaint_without_calling_llm():
    client = FakeClient('{"category":"Unknown","priority":"Low"}')
    classifier = MaintenanceClassifier(client=client)

    with pytest.raises(ValueError, match="at least 3 characters"):
        classifier.classify("  x  ")

    assert client.calls == []


def test_ollama_connection_failure_is_clear():
    classifier = MaintenanceClassifier(
        base_url="http://localhost:11434",
        client=FakeClient(error=httpx.ConnectError("connection refused")),
    )

    with pytest.raises(LLMClassificationError, match="Make sure Ollama"):
        classifier.classify("Motor is overheating")


def test_missing_ollama_model_is_clear():
    classifier = MaintenanceClassifier(
        model="llama3.2:3b",
        client=FakeClient(
            error=ollama.ResponseError(
                "model 'llama3.2:3b' not found", status_code=404
            )
        ),
    )

    with pytest.raises(OllamaModelNotFoundError, match="ollama pull llama3.2:3b"):
        classifier.classify("Motor is overheating")


def test_model_and_url_are_read_from_environment(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "llama3.2:3b")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")
    fake_client = FakeClient('{"category":"Electrical","priority":"High"}')

    classifier = MaintenanceClassifier(client=fake_client)
    classifier.classify("Motor wiring is damaged")

    assert classifier.model == "llama3.2:3b"
    assert classifier.base_url == "http://localhost:11434"
    assert fake_client.calls[0]["format"]["type"] == "object"
