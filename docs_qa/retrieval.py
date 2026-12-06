import math
import re
from collections import Counter

from .ingest import tokenize
from .models import Chunk, SearchResult

PHRASE_RE = re.compile(r"[a-z0-9]+(?:['-][a-z0-9]+)?(?:\s+[a-z0-9]+(?:['-][a-z0-9]+)?)+", re.IGNORECASE)
STOP_WORDS = {"a", "an", "and", "are", "for", "how", "i", "is", "of", "the", "to", "what", "where", "when", "with"}


class Retriever:
    def __init__(self, chunks: list[Chunk]) -> None:
        self.chunks = chunks
        self.document_frequency = Counter(
            token for chunk in chunks for token in set(chunk.tokens)
        )

    def search(self, question: str, top_k: int = 3) -> list[SearchResult]:
        query_tokens = tuple(token for token in tokenize(question) if token not in STOP_WORDS)
        if not query_tokens:
            return []
        query_set = set(query_tokens)
        query_phrases = {phrase.lower() for phrase in PHRASE_RE.findall(question)}
        results: list[SearchResult] = []
        for chunk in self.chunks:
            chunk_set = set(chunk.tokens)
            overlap = query_set & chunk_set
            if not overlap:
                continue
            coverage = len(overlap) / len(query_set)
            rarity = sum(math.log((len(self.chunks) + 1) / (self.document_frequency[t] + 1)) for t in overlap)
            rarity_bonus = min(0.25, rarity / max(1, len(query_set) * 3))
            phrase_bonus = min(0.25, sum(0.12 for phrase in query_phrases if phrase in chunk.text.lower()))
            title_bonus = 0.12 if query_set & set(tokenize(chunk.title)) else 0.0
            score = min(1.0, (coverage * 0.62) + rarity_bonus + phrase_bonus + title_bonus)
            results.append(SearchResult(chunk, score, tuple(sorted(overlap))))
        return sorted(results, key=lambda item: item.score, reverse=True)[:top_k]
