from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    source: str
    title: str
    heading: str
    text: str
    tokens: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["tokens"] = list(self.tokens)
        return value

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Chunk":
        return cls(
            chunk_id=value["chunk_id"],
            source=value["source"],
            title=value["title"],
            heading=value.get("heading", ""),
            text=value["text"],
            tokens=tuple(value.get("tokens", [])),
        )


@dataclass(frozen=True)
class SearchResult:
    chunk: Chunk
    score: float
    matched_terms: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class Answer:
    answer: str
    abstained: bool
    sources: tuple[dict[str, str], ...] = field(default_factory=tuple)
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "answer": self.answer,
            "abstained": self.abstained,
            "sources": list(self.sources),
            "confidence": round(self.confidence, 3),
        }
