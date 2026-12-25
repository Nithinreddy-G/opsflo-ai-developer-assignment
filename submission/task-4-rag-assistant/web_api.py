from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from embeddings import EmbeddingError
from llm_handler import GenerationError
from main import build_assistant, load_configuration


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    load_configuration()
    assistant, indexed_chunks = build_assistant()
    app.state.assistant = assistant
    app.state.indexed_chunks = indexed_chunks
    yield


app = FastAPI(
    title="OpsFlo Task 4 API",
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)


class QuestionRequest(BaseModel):
    question: str = Field(max_length=2000)

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question must not be blank")
        return cleaned


@app.get("/health")
def health() -> dict[str, int | str]:
    return {"status": "ok", "indexed_chunks": app.state.indexed_chunks}


@app.post("/ask")
def ask(request: QuestionRequest) -> dict:
    try:
        response = app.state.assistant.ask(request.question)
    except (EmbeddingError, GenerationError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return response.model_dump(mode="json")
