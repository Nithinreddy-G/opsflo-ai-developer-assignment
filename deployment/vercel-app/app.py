import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator


ROOT_DIRECTORY = Path(__file__).resolve().parent
INDEX_FILE = ROOT_DIRECTORY / "public" / "index.html"
BACKEND_TIMEOUT_SECONDS = 240.0

app = FastAPI(
    title="OpsFlo Maintenance Assistant",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
)


class ComplaintRequest(BaseModel):
    complaint: str = Field(max_length=2000)

    @field_validator("complaint")
    @classmethod
    def clean_complaint(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Complaint must contain at least 3 characters")
        return cleaned


class QuestionRequest(BaseModel):
    question: str = Field(max_length=2000)

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question must not be blank")
        return cleaned


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(INDEX_FILE)


async def forward_to_backend(path: str, payload: dict | None = None) -> JSONResponse:
    backend_url = os.getenv("OPSFLO_BACKEND_URL", "").rstrip("/")
    api_token = os.getenv("OPSFLO_API_TOKEN", "")
    if not backend_url or not api_token:
        raise HTTPException(
            status_code=503,
            detail="The self-hosted OpsFlo backend is not configured.",
        )

    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(BACKEND_TIMEOUT_SECONDS, connect=10.0)
        ) as client:
            response = await client.request(
                "GET" if payload is None else "POST",
                f"{backend_url}{path}",
                json=payload,
                headers={"Authorization": f"Bearer {api_token}"},
            )
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=504,
            detail="The self-hosted backend did not respond in time.",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="Could not reach the self-hosted backend. Check that the PC and tunnel are online.",
        ) from exc

    try:
        content = response.json()
    except ValueError as exc:
        content_type = response.headers.get("content-type", "unknown")
        raise HTTPException(
            status_code=502,
            detail=(
                "The self-hosted backend returned a non-JSON response "
                f"(HTTP {response.status_code}, content-type {content_type}). "
                "Check the local gateway and tunnel."
            ),
        ) from exc
    return JSONResponse(status_code=response.status_code, content=content)


@app.get("/api/health")
async def health() -> JSONResponse:
    return await forward_to_backend("/health")


@app.post("/api/task1/classify")
async def classify(request: ComplaintRequest) -> JSONResponse:
    return await forward_to_backend(
        "/task1/classify",
        {"complaint": request.complaint},
    )


@app.post("/api/task4/ask")
async def ask(request: QuestionRequest) -> JSONResponse:
    return await forward_to_backend(
        "/task4/ask",
        {"question": request.question},
    )
