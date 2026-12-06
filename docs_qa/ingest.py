import json
import re
from pathlib import Path

from .models import Chunk

TOKEN_RE = re.compile(r"[a-z0-9]+(?:['-][a-z0-9]+)?", re.IGNORECASE)


def tokenize(text: str) -> tuple[str, ...]:
    return tuple(TOKEN_RE.findall(text.lower()))


def build_index(docs_dir: Path) -> list[Chunk]:
    source_path = docs_dir / "docs.json"
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    chunks: list[Chunk] = []
    for document in payload["docs"]:
        doc_id = str(document["doc_id"])
        title = str(document["title"])
        content = str(document["content"]).strip()
        chunks.append(
            Chunk(
                chunk_id=doc_id,
                source=doc_id,
                title=title,
                heading=title,
                text=content,
                tokens=tokenize(f"{title} {content}"),
            )
        )
    return chunks


def save_index(chunks: list[Chunk], index_path: Path) -> None:
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(
        json.dumps([chunk.to_dict() for chunk in chunks], indent=2), encoding="utf-8"
    )


def load_index(index_path: Path) -> list[Chunk]:
    return [Chunk.from_dict(item) for item in json.loads(index_path.read_text(encoding="utf-8"))]
