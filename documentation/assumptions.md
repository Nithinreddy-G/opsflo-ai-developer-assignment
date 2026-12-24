# Assumptions

## Task 1

- Every complaint is assigned exactly one of: Electrical, Mechanical, Sensor, or Unknown.
- Every complaint is assigned exactly one priority: Low, Medium, or High.
- SQLite is sufficient for the assignment demonstration.
- Ollama with `llama3.2:3b` performs classification; Pydantic validates its
  structured output, with no keyword-only or rule-based fallback.

## Task 4

- The local maintenance document collection is the source of truth.
- Answers must be rejected or qualified when supporting context is unavailable.
- ChromaDB persistent storage is suitable for a local demonstration.
- Document and query text use one embedding model consistently.
- Ollama serves the local generation model and local embedding model without an API key.

