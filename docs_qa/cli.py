import argparse
import json
from pathlib import Path

from .answer import AnswerAgent
from .ingest import build_index, load_index, save_index
from .retrieval import Retriever

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DOCS = ROOT / "data" / "docs"
DEFAULT_INDEX = ROOT / "data" / "index.json"


def make_agent(index_path: Path, docs_dir: Path) -> AnswerAgent:
    if not index_path.exists():
        save_index(build_index(docs_dir), index_path)
    return AnswerAgent(Retriever(load_index(index_path)))


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the Solstice documentation agent")
    parser.add_argument("question", nargs="?", help="Question to ask")
    parser.add_argument("--reindex", action="store_true", help="Rebuild the local document index")
    parser.add_argument("--docs", type=Path, default=DEFAULT_DOCS)
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    args = parser.parse_args()
    if args.reindex or not args.index.exists():
        save_index(build_index(args.docs), args.index)
        print(f"Indexed documents in {args.index}")
    if not args.question:
        parser.error("a question is required unless only indexing is needed")
    result = make_agent(args.index, args.docs).ask(args.question)
    print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
