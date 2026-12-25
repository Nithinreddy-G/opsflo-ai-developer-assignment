# Task 1: Intelligent Maintenance Agent

## Overview

This terminal application uses the local `llama3.2:3b` model through Ollama to
classify industrial maintenance complaints, validates the structured response
with Pydantic, stores the result in SQLite, and displays previous records.

Ollama replaces the paid OpenAI API dependency. Once the model is downloaded,
classification runs locally and does not require an API key or send complaints
to an external LLM service.

## Requirements and features

- Complaint classification into exactly `Electrical`, `Mechanical`, `Sensor`,
  or `Unknown`
- Priority assignment to exactly `Low`, `Medium`, or `High`
- Schema-constrained JSON generation and Pydantic validation
- SQLite persistence and record retrieval
- Interactive terminal menu
- Clear errors for invalid LLM responses, missing models, and unavailable
  Ollama service

Priority guidance considers safety, equipment downtime, production impact, and
fault severity. Complaints without enough information should be classified as
`Unknown`.

## Technology stack and architecture

- Python 3.10+
- Ollama Python library and local Ollama runtime
- `llama3.2:3b`
- Pydantic, SQLite, python-dotenv, pytest

```text
Terminal -> main.py -> classifier.py -> Ollama at localhost:11434
                       |              -> JSON schema-constrained response
                       -> models.py validates classification
                       -> database.py stores/retrieves SQLite records
```

## Project layout

```text
main.py
classifier.py
database.py
models.py
prompt.py
requirements.txt
.env.example
database/maintenance.db
tests/
```

## Install Ollama and the model

Install Ollama for your operating system from https://ollama.com/download.
Start the Ollama application/service, then from a terminal run:

```powershell
ollama pull llama3.2:3b
ollama list
```

The default local server endpoint is `http://localhost:11434`. No API key is
used or required.

Verify the local runtime and model in Windows PowerShell:

```powershell
ollama --version
ollama list
Invoke-RestMethod http://localhost:11434/api/tags
```

If the Ollama server is not already running, start it in a separate terminal:

```powershell
ollama serve
```

## Optional environment configuration

Defaults work without an environment file. To configure the model or local
server, copy the template:

```powershell
Copy-Item task-1-maintenance-agent\.env.example task-1-maintenance-agent\.env
```

Template values:

```dotenv
OLLAMA_MODEL=llama3.2:3b
OLLAMA_BASE_URL=http://localhost:11434
```

The `.env` file is ignored by Git.

## Python setup

From the combined assignment repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r task-1-maintenance-agent/requirements.txt
ollama pull llama3.2:3b
```

To use the optional Task 1 configuration file:

```powershell
Copy-Item task-1-maintenance-agent\.env.example task-1-maintenance-agent\.env
```

## Run the application

Ensure Ollama is running and `llama3.2:3b` is downloaded. Run from the
combined assignment repository root:

```powershell
python task-1-maintenance-agent\main.py
```

Choose 1 to enter a complaint, 2 to view saved records, or 3 to exit. Each
successful classification is displayed as JSON and stored in
`task-1-maintenance-agent/database/maintenance.db`.

Example complaints:

- "The industrial motor is overheating and producing a burning smell."
- "The conveyor belt is making unusual noise."
- "The temperature sensor is not responding."
- "The machine has completely stopped due to severe overheating."
- "Something is wrong."

## Output and database

Example output shape (illustrative, not a live model result):

```json
{
  "complaint": "The industrial motor is overheating and producing a burning smell.",
  "category": "Electrical",
  "priority": "High",
  "created_at": "2026-12-24T09:30:00+00:00"
}
```

The `maintenance_complaints` table stores `id`, `complaint`, `category`,
`priority`, and the ISO 8601 `created_at` timestamp. Queries use parameters.

## Verified local smoke test

A live request to the local `llama3.2:3b` model classified this complaint:

```text
The industrial motor is overheating and producing a burning smell.
```

The validated result was `Electrical` / `High`. The terminal displayed the
structured JSON, inserted the result into a temporary SQLite database, and
retrieved the stored record. The test database was temporary and did not alter
the assignment database.

## Tests

Tests mock Ollama and do not invoke the model or require a running server:

```powershell
python -m pytest task-1-maintenance-agent\tests -v
```

## Assumptions and trade-offs

- Ollama is installed and running on the local machine.
- The model is downloaded before complaint submission.
- SQLite is adequate for a single-user local demonstration.
- A local model avoids API charges and remote complaint disclosure, but uses
  local compute and may be slower or less capable than hosted models.
- Pydantic rejects unsupported category/priority values rather than accepting
  arbitrary model output.

## Limitations and production improvements

- Classification quality depends on the local model and prompt.
- There is no authentication or multi-user coordination.
- Production deployment should add audit logging, human review for high-risk
  complaints, evaluation against labeled cases, and monitored model updates.
