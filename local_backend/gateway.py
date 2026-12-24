import asyncio
import hmac
import os
import time
from collections import deque

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import Response


REPOSITORY_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(REPOSITORY_ROOT, ".env"))

TASK1_URL = os.getenv("OPSFLO_TASK1_URL", "http://127.0.0.1:8111").rstrip("/")
TASK4_URL = os.getenv("OPSFLO_TASK4_URL", "http://127.0.0.1:8112").rstrip("/")
RATE_LIMIT_COUNT = 30
RATE_LIMIT_WINDOW_SECONDS = 60
recent_requests: deque[float] = deque()
rate_limit_lock = asyncio.Lock()

app = FastAPI(title="OpsFlo Local Gateway", docs_url=None, redoc_url=None)


async def require_token(authorization: str | None = Header(default=None)) -> None:
    expected = os.getenv("OPSFLO_API_TOKEN", "")
    if not expected:
        raise HTTPException(status_code=503, detail="Backend API token is not configured")
    supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


async def enforce_rate_limit() -> None:
    now = time.monotonic()
    async with rate_limit_lock:
        while recent_requests and now - recent_requests[0] >= RATE_LIMIT_WINDOW_SECONDS:
            recent_requests.popleft()
        if len(recent_requests) >= RATE_LIMIT_COUNT:
            raise HTTPException(
                status_code=429,
                detail="Request limit reached; try again in a minute.",
                headers={"Retry-After": str(RATE_LIMIT_WINDOW_SECONDS)},
            )
        recent_requests.append(now)


async def forward(worker_url: str, path: str, body: dict | None = None) -> Response:
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(240.0, connect=5.0)) as client:
            response = await client.request(
                "GET" if body is None else "POST",
                f"{worker_url}{path}",
                json=body,
            )
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="Local AI service timed out") from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="A local OpsFlo service is unavailable",
        ) from exc
    return Response(
        content=response.content,
        status_code=response.status_code,
        media_type=response.headers.get("content-type", "application/json"),
    )


@app.get("/health")
async def health(_: None = Depends(require_token)) -> dict[str, str]:
    task1_response = await forward(TASK1_URL, "/health")
    task4_response = await forward(TASK4_URL, "/health")
    if task1_response.status_code != 200 or task4_response.status_code != 200:
        raise HTTPException(status_code=503, detail="A local OpsFlo service is not ready")
    return {
        "status": "ok",
        "task1": "ready",
        "task4": "ready",
    }


@app.post("/task1/classify")
async def classify(
    body: dict,
    _: None = Depends(require_token),
) -> Response:
    await enforce_rate_limit()
    return await forward(TASK1_URL, "/classify", body)


@app.post("/task4/ask")
async def ask(
    body: dict,
    _: None = Depends(require_token),
) -> Response:
    await enforce_rate_limit()
    return await forward(TASK4_URL, "/ask", body)
