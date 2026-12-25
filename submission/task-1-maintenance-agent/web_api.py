from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator


TASK_DIRECTORY = Path(__file__).resolve().parent
REPOSITORY_ROOT = TASK_DIRECTORY.parent
DATABASE_PATH = TASK_DIRECTORY / "database" / "maintenance.db"
load_dotenv(REPOSITORY_ROOT / ".env")

from classifier import LLMClassificationError, MaintenanceClassifier
from database import DatabaseError, MaintenanceDatabase


app = FastAPI(title="OpsFlo Task 1 API", docs_url=None, redoc_url=None)


class ComplaintRequest(BaseModel):
    complaint: str = Field(max_length=2000)

    @field_validator("complaint")
    @classmethod
    def clean_complaint(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Complaint must contain at least 3 characters")
        return cleaned


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/classify")
def classify(request: ComplaintRequest) -> dict:
    try:
        result = MaintenanceClassifier().classify(request.complaint)
        stored = MaintenanceDatabase(DATABASE_PATH).insert(result)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except LLMClassificationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return stored.model_dump(mode="json")
