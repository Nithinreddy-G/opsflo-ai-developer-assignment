from fastapi.testclient import TestClient

import web_api
from models import ComplaintResult, StoredComplaint


def test_web_api_classifies_and_stores_complaint(monkeypatch):
    class FakeClassifier:
        def classify(self, complaint):
            return ComplaintResult(
                complaint=complaint,
                category="Mechanical",
                priority="Medium",
            )

    class FakeDatabase:
        def __init__(self, db_path):
            self.db_path = db_path

        def insert(self, result):
            return StoredComplaint(id=1, **result.model_dump())

    monkeypatch.setattr(web_api, "MaintenanceClassifier", FakeClassifier)
    monkeypatch.setattr(web_api, "MaintenanceDatabase", FakeDatabase)

    response = TestClient(web_api.app).post(
        "/classify",
        json={"complaint": "  Conveyor belt is making noise  "},
    )

    assert response.status_code == 200
    assert response.json()["complaint"] == "Conveyor belt is making noise"
    assert response.json()["category"] == "Mechanical"
    assert response.json()["priority"] == "Medium"
    assert response.json()["id"] == 1


def test_web_api_rejects_short_complaint_before_classification(monkeypatch):
    def fail_if_called():
        raise AssertionError("Classifier must not be called for invalid input")

    monkeypatch.setattr(web_api, "MaintenanceClassifier", fail_if_called)

    response = TestClient(web_api.app).post(
        "/classify",
        json={"complaint": "  x  "},
    )

    assert response.status_code == 422
