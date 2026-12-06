from pathlib import Path

from .cli import DEFAULT_DOCS, DEFAULT_INDEX, make_agent

try:
    from fastapi import FastAPI
    from pydantic import BaseModel
except ImportError as exc:  # pragma: no cover - exercised only without optional API deps
    raise RuntimeError("Install API dependencies with: pip install -e '.[api]'") from exc


class AskRequest(BaseModel):
    question: str


app = FastAPI(title="Solstice Docs Q&A Agent", version="0.1.0")
agent = make_agent(DEFAULT_INDEX, DEFAULT_DOCS)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest) -> dict:
    return agent.ask(request.question).to_dict()
