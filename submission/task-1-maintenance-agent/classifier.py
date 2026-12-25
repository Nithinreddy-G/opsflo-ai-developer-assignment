import json
import os
import httpx
import ollama
from pydantic import ValidationError

from models import ClassificationDecision, ComplaintResult
from prompt import CLASSIFICATION_SYSTEM_PROMPT, build_classification_prompt


class LLMClassificationError(RuntimeError):
    pass


class OllamaModelNotFoundError(LLMClassificationError):
    pass


class MaintenanceClassifier:
    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
        client: object | None = None,
    ) -> None:
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.2:3b")
        self.base_url = base_url or os.getenv(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        )
        self.client = client if client is not None else ollama.Client(host=self.base_url)

    def classify(self, complaint: str) -> ComplaintResult:
        if not isinstance(complaint, str):
            raise ValueError("Complaint must be a non-empty string")
        cleaned_complaint = complaint.strip()
        if not cleaned_complaint:
            raise ValueError("Complaint must be a non-empty string")
        if len(cleaned_complaint) < 3:
            raise ValueError("Complaint must contain at least 3 characters")
        if len(cleaned_complaint) > 2000:
            raise ValueError("Complaint must not exceed 2000 characters")

        try:
            response = self.client.chat(
                model=self.model,
                format=ClassificationDecision.model_json_schema(),
                options={"temperature": 0},
                messages=[
                    {"role": "system", "content": CLASSIFICATION_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": build_classification_prompt(cleaned_complaint),
                    },
                ],
            )
            content = response.message.content
            if not content:
                raise LLMClassificationError("The LLM returned an empty response")
            decision = ClassificationDecision.model_validate(json.loads(content))
            return ComplaintResult(
                complaint=cleaned_complaint,
                category=decision.category,
                priority=decision.priority,
            )
        except json.JSONDecodeError as exc:
            raise LLMClassificationError("The LLM returned invalid JSON") from exc
        except ValidationError as exc:
            raise LLMClassificationError(
                "The LLM returned invalid classification data. "
                "Allowed categories are Electrical, Mechanical, Sensor, Unknown; "
                "allowed priorities are Low, Medium, High."
            ) from exc
        except ollama.ResponseError as exc:
            if exc.status_code == 404 and "model" in exc.error.lower():
                raise OllamaModelNotFoundError(
                    f"Ollama model '{self.model}' was not found. "
                    f"Download it with: ollama pull {self.model}"
                ) from exc
            raise LLMClassificationError(
                f"Ollama returned an error (HTTP {exc.status_code}): {exc.error}"
            ) from exc
        except httpx.ConnectError as exc:
            raise LLMClassificationError(
                f"Could not connect to Ollama at {self.base_url}. "
                "Make sure Ollama is installed and running."
            ) from exc
        except httpx.TimeoutException as exc:
            raise LLMClassificationError(
                f"Ollama at {self.base_url} did not respond before the request timed out."
            ) from exc
        except Exception as exc:
            if isinstance(exc, LLMClassificationError):
                raise
            raise LLMClassificationError(
                f"Ollama classification failed: {type(exc).__name__}: {exc}"
            ) from exc
