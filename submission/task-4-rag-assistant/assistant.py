from pathlib import Path

from llm_handler import OllamaAnswerGenerator
from logger import RetrievalLogger
from models import RAGResponse
from retriever import MaintenanceRetriever
from relevance import answer_is_grounded, rank_relevant_chunks


NO_CONTEXT_ANSWER = (
    "The maintenance knowledge base does not provide enough information to answer."
)
class RAGAssistant:
    def __init__(
        self,
        retriever: MaintenanceRetriever,
        answer_generator: OllamaAnswerGenerator,
        logger: RetrievalLogger,
    ) -> None:
        self.retriever = retriever
        self.answer_generator = answer_generator
        self.logger = logger

    def ask(self, question: str, top_k: int = 3) -> RAGResponse:
        retrieved_chunks = self.retriever.retrieve(question, top_k=top_k)
        chunks = rank_relevant_chunks(question, retrieved_chunks, top_k)
        if chunks:
            decision = self.answer_generator.generate(question, chunks)
        else:
            decision = None

        supported = (
            decision is not None
            and decision.supported
            and answer_is_grounded(decision.answer, chunks)
        )
        answer = decision.answer if supported else NO_CONTEXT_ANSWER
        response = RAGResponse(
            question=question,
            answer=answer,
            supported=supported,
            sources=sorted({chunk.source for chunk in chunks}) if supported else [],
            retrieved_chunks=chunks,
        )
        self.logger.log(response)
        return response
