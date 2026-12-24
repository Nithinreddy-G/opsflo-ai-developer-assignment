# OpsFlo AI Developer Intern Assignment

This repository is for the OpsFlo AI Developer Intern assessment. Current
implementation work is focused on:

- **Task 1:** Intelligent Maintenance Agent
- **Task 4:** Retrieval-Based AI Assistant (RAG)

## Live demo

[Open the Vercel demo](https://opsflo-ai-developer-assignment.vercel.app).
The application uses Ollama, SQLite, and ChromaDB on the self-hosted Windows
backend, so that PC and its tunnel must remain online. The current Cloudflare
Quick Tunnel URL is temporary; if it changes, update the Vercel production
`OPSFLO_BACKEND_URL` and redeploy.

## Phase status

- [x] Phase 1: project structure and foundation
- [x] Phase 2: Task 1 implementation
- [x] Task 1 local Ollama migration
- [x] Phase 3: Task 4 implementation
- [x] Phase 4: integration testing and documentation
- [x] Phase 5: combined submission packaging

## Repository structure

```text
task-1-maintenance-agent/
  tests/
task-4-rag-assistant/
  tests/
documentation/
sample_inputs/
sample_outputs/
deployment/
  vercel-app/
tests/
```

## Prerequisites

- Python 3.10 or newer
- Git
- Ollama installed locally for both tasks

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

Keep Ollama running locally. Each task has an optional `.env.example` for
overriding its local model and Ollama host.

## Configuration

| Variable | Purpose |
|---|---|
| `OLLAMA_MODEL` | Local model name; defaults to `llama3.2:3b` |
| `OLLAMA_BASE_URL` | Local Ollama endpoint; defaults to `http://localhost:11434` |
| `OLLAMA_EMBEDDING_MODEL` | Task 4 embedding model; defaults to `nomic-embed-text` |

## Security

Task 1 does not require an API key or send complaint data to a paid API.
Environment files are ignored by Git.

## Run Task 1

```powershell
python task-1-maintenance-agent\main.py
```

See [Task 1 documentation](task-1-maintenance-agent/README.md) for testing and
usage details.

## Run Task 4

```powershell
python task-4-rag-assistant\main.py
```

Task 4 uses `llama3.2:3b` for grounded responses and `nomic-embed-text` for
local embeddings. See [Task 4 documentation](task-4-rag-assistant/README.md).

## Tests

Run each task's suite separately because both modules define a `models.py`:

```powershell
python -m pytest task-1-maintenance-agent/tests -v
python -m pytest task-4-rag-assistant/tests -v
```

## Documentation

- [Assumptions](documentation/assumptions.md)
- [Trade-offs](documentation/tradeoffs.md)
- [Production improvements](documentation/production_improvements.md)
- [Architecture](documentation/architecture.md)
- [Vercel deployment guide](deployment/README.md)

## Vercel web demo

The Vercel site is a web interface and secure API proxy. Ollama, SQLite, and
ChromaDB remain on your Windows PC; the PC, local services, and tunnel must stay
running for live AI requests. See the [deployment guide](deployment/README.md)
for setup and limitations.

