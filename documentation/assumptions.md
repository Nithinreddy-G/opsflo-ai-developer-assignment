# Assumptions

## Task 1

- Every complaint is assigned exactly one of: Electrical, Mechanical, Sensor, or Unknown.
- Every complaint is assigned exactly one priority: Low, Medium, or High.
- SQLite is sufficient for the assignment demonstration.
- A rule-based classifier may provide a dependency-free baseline, while an optional
  LLM-backed classifier may improve natural-language coverage.

## Task 4

- The local maintenance document collection is the source of truth.
- Answers must be rejected or qualified when supporting context is unavailable.
- ChromaDB persistent storage is suitable for a local demonstration.
- Document and query text use one embedding model consistently.
- Ollama serves the local generation model and local embedding model without an API key.

