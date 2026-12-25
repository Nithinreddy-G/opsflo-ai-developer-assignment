# Architecture

## Task 1

```mermaid
flowchart LR
    U[User complaint] --> I[CLI input]
    I --> C[Classifier]
    C --> V[Pydantic validation]
    V --> J[Structured JSON]
    J --> D[SQLite database]
    D --> R[Stored record confirmation]
```

## Task 4

```mermaid
flowchart LR
    Docs[Local maintenance documents] --> Load[Document loader]
    Load --> Chunk[Recursive text chunking]
    Chunk --> Embed[Ollama embedding model]
    Embed --> Store[Persistent ChromaDB]
    Query[User question] --> QEmbed[Ollama query embedding]
    QEmbed --> Retrieve[Cosine similarity retrieval]
    Store --> Retrieve
    Retrieve --> Context[Retrieved chunks]
    Context --> LLM[Local Ollama grounded generation]
    LLM --> Answer[Validated answer or unsupported fallback]
    Context --> Log[Retrieval JSONL log]
    Answer --> Log
```

