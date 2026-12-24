# Trade-offs

| Decision | Alternative | Reason |
|---|---|---|
| SQLite for Task 1 | PostgreSQL | Local setup is lightweight and requires no server |
| ChromaDB for Task 4 | Hosted vector database | Local persistence is simple and reproducible |
| Local Ollama models | Paid hosted LLM APIs | Avoids per-request charges and sends no maintenance text to a hosted LLM |
| CLI interface | Web frontend | The assignment does not require a frontend |

