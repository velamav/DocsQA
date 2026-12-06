from .models import Answer, SearchResult
from .retrieval import Retriever


class AnswerAgent:
    """Retrieval-first agent that abstains when evidence is weak or ambiguous."""

    def __init__(self, retriever: Retriever, min_score: float = 0.48, min_margin: float = 0.04) -> None:
        self.retriever = retriever
        self.min_score = min_score
        self.min_margin = min_margin

    def ask(self, question: str) -> Answer:
        results = self.retriever.search(question)
        if not results:
            return self._unknown()
        best = results[0]
        competing = next((result for result in results[1:] if result.chunk.source != best.chunk.source), None)
        if best.score < self.min_score or (
            competing is not None and best.score - competing.score < self.min_margin
        ):
            return self._unknown(best.score)
        chunk = best.chunk
        answer = chunk.text.strip()
        source = {"title": chunk.title, "article": chunk.source, "heading": chunk.heading}
        return Answer(answer, False, (source,), best.score)

    @staticmethod
    def _unknown(confidence: float = 0.0) -> Answer:
        return Answer("I don’t have an answer for that in the documentation.", True, (), confidence)
