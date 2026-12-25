import re

from models import RetrievedChunk


MAX_COSINE_DISTANCE = 0.85
MIN_QUERY_TERM_MATCHES = 2
MIN_QUERY_TERM_COVERAGE = 0.2

_STOP_WORDS = {
    "a",
    "about",
    "after",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "before",
    "but",
    "by",
    "can",
    "could",
    "do",
    "does",
    "for",
    "from",
    "how",
    "i",
    "if",
    "in",
    "is",
    "it",
    "my",
    "of",
    "on",
    "or",
    "should",
    "that",
    "the",
    "this",
    "to",
    "was",
    "were",
    "what",
    "when",
    "which",
    "with",
    "would",
    "you",
}

_TERM_ALIASES = {
    "alarms": "fault",
    "display": "indicate",
    "displayed": "indicate",
    "displays": "indicate",
    "faults": "fault",
    "indicates": "indicate",
    "indicated": "indicate",
    "motor": "motor",
    "motors": "motor",
    "receive": "receive",
    "received": "receive",
    "receives": "receive",
    "receiving": "receive",
    "show": "indicate",
    "showed": "indicate",
    "showing": "indicate",
    "shows": "indicate",
    "vibrating": "vibration",
    "vibrates": "vibration",
    "vibration": "vibration",
}


def content_terms(text: str) -> set[str]:
    terms: set[str] = set()
    for token in re.findall(r"[a-z0-9]+", text.lower()):
        if token in _STOP_WORDS:
            continue
        canonical = _TERM_ALIASES.get(token)
        if canonical is None:
            canonical = token[:-1] if token.endswith("s") and len(token) > 4 else token
        terms.add(canonical)
    return terms


def relevant_term_coverage(question: str, chunk: RetrievedChunk) -> float:
    query_terms = content_terms(question)
    if not query_terms:
        return 0.0
    return len(query_terms & content_terms(chunk.text)) / len(query_terms)


def is_relevant_chunk(question: str, chunk: RetrievedChunk) -> bool:
    query_terms = content_terms(question)
    matching_terms = query_terms & content_terms(chunk.text)
    return (
        chunk.distance <= MAX_COSINE_DISTANCE
        and len(matching_terms) >= MIN_QUERY_TERM_MATCHES
        and len(matching_terms) / max(len(query_terms), 1)
        >= MIN_QUERY_TERM_COVERAGE
    )


def rank_relevant_chunks(
    question: str,
    chunks: list[RetrievedChunk],
    top_k: int,
) -> list[RetrievedChunk]:
    relevant = [chunk for chunk in chunks if is_relevant_chunk(question, chunk)]
    return sorted(
        relevant,
        key=lambda chunk: (
            -(
                0.7 * relevant_term_coverage(question, chunk)
                + 0.3 * (1 - chunk.distance)
            ),
            chunk.distance,
        ),
    )[:top_k]


def answer_is_grounded(answer: str, chunks: list[RetrievedChunk]) -> bool:
    answer_terms = content_terms(answer)
    if not answer_terms or not chunks:
        return False
    evidence_terms = set().union(*(content_terms(chunk.text) for chunk in chunks))
    return answer_terms <= evidence_terms
