# Solstice Docs Q&A Assistant — Solution Design

## Problem and goal

Solstice Learning needs a lightweight assistant for support and customer admins who want direct answers to common product questions (for example, password resets, export limits, and billing cycles). The assistant should answer from Solstice’s documentation and be deliberately conservative: when the documentation does not support an answer, it should clearly say that it does not know rather than inventing a response.

The v1 goal is a reliable documentation question-answering flow over the supplied synthetic articles. It is not intended to replace support agents, answer questions about undocumented product behavior, or perform account-specific actions.

## Assumptions

- The six supplied articles are the complete v1 knowledge base and are the source of truth.
- Articles are plain text/Markdown and are small enough to process synchronously.
- Questions are in English and usually describe one support intent at a time.
- A useful answer must be traceable to one or more retrieved passages; general model knowledge is not an acceptable source.
- The initial deployment can tolerate a small local service or command-line interface. Authentication, multi-tenant isolation, analytics, and document authoring workflows are future concerns.
- Documentation changes are infrequent enough for an explicit re-index step in v1.

## Proposed approach

I would implement a retrieval-first pipeline with an explicit abstention threshold:

1. **Ingest and chunk.** Read each article, preserve its title and source identifier, and split it into overlapping chunks at paragraph or heading boundaries. Keep chunks short enough to be focused while retaining the surrounding context needed to interpret limits, exceptions, and procedures.
2. **Normalize the question and chunks.** Lowercase text, normalize punctuation, and tokenize words. Preserve useful phrases such as “password reset” and “billing cycle” rather than relying only on individual words. Remove only low-value stop words; product terms and numbers must remain searchable.
3. **Retrieve candidates.** Score chunks using a simple lexical ranking that combines exact phrase matches, token overlap, and a modest title/heading boost. Return the top few candidates, while retaining their source metadata.
4. **Decide whether to answer.** Apply an evidence threshold based on the best score and the gap between the best and second-best candidates. If no candidate clears the threshold, or if the evidence is weak/ambiguous, return: “I don’t have an answer for that in the documentation.” This decision is made before answer generation.
5. **Compose a grounded response.** For v1, return the best supporting excerpt(s) with a concise explanation and source title. If an LLM is added, it receives only the retrieved passages and must be instructed to say it cannot answer when those passages are insufficient. The implementation should still validate that the generated response is grounded in the retrieved text.
6. **Expose provenance.** Every non-abstaining answer includes the article title (and, where practical, a heading or chunk reference) so a support user can verify it.

This design intentionally starts with deterministic keyword retrieval. It is easy to run locally, inspect, test, and explain during the case-study review. The starter keyword helpers can be reused and extended rather than introducing an unnecessary external dependency.

## Working implementation architecture

The implementation is a small layered Python service with a command-line entry point for the take-home demo and an HTTP API boundary that can be enabled for a later UI.

```text
                         +----------------------+
                         | CLI / HTTP client     |
                         +----------+-----------+
                                    |
                         +----------v-----------+
                         | Query service         |
                         | orchestration        |
                         +----+------------+----+
                              |            |
                    +---------v--+   +-----v------+
                    | Retriever  |   | Answer      |
                    | rank chunks|   | policy      |
                    +---------+--+   | threshold + |
                              |      | abstention  |
                         +----v------+-----+-------+
                         | Indexed document     |
                         | chunks + metadata     |
                         +----+-----------------+
                              ^
                         +----+-----------------+
                         | Ingestion/indexer    |
                         | Markdown -> chunks   |
                         +----------------------+
```

### Runtime flow

1. The indexer reads the documentation directory, splits articles into chunks, normalizes text, and writes a local JSON index containing chunk text, title, heading, and source path.
2. The query service normalizes the incoming question and asks the retriever for the top candidate chunks.
3. The answer policy evaluates the top score, score margin, and evidence quality. It returns an explicit abstention when confidence is below the configured threshold.
4. For a supported question, the response formatter returns a concise answer assembled from the retrieved excerpt and includes the source article and relevant heading.
5. The CLI prints the answer and provenance. The HTTP layer returns the same response as JSON, so the interface can later be replaced by a web frontend without changing retrieval behavior.

### Recommended tech stack

| Layer | Technology | Why |
|---|---|---|
| Language | Python 3.11+ | Fast iteration, strong text-processing ecosystem, easy local execution |
| API | FastAPI | Lightweight typed HTTP API with automatic OpenAPI documentation |
| Data models | Pydantic | Validates query, retrieval result, and response contracts |
| Retrieval | Python standard library tokenization plus BM25-style or weighted lexical scoring | Deterministic, explainable, and sufficient for the small seed corpus |
| Persistence | JSON index on the local filesystem | No database or infrastructure required for v1; easy to inspect and rebuild |
| CLI | `argparse` or Typer | Supports a clear demo command and batch evaluation of example questions |
| Tests | pytest | Unit tests for chunking/scoring and end-to-end tests for answer/abstain behavior |
| Quality tooling | Ruff and optionally mypy | Consistent formatting/linting and early detection of interface mistakes |
| Packaging/runtime | `pyproject.toml` with a virtual environment; optional Dockerfile | Reproducible local setup with a straightforward deployment path |
| Generation | None in the baseline | Avoids an LLM dependency and makes grounding behavior deterministic |

Suggested project layout:

```text
src/docs_qa/
  models.py       # Pydantic request, chunk, result, and response types
  ingest.py       # document loading, chunking, normalization, indexing
  retrieval.py    # lexical scoring and top-k retrieval
  answer.py       # confidence threshold, abstention, response formatting
  api.py          # FastAPI application and /ask endpoint
  cli.py          # local command-line entry point
tests/
  test_ingest.py
  test_retrieval.py
  test_answering.py
data/docs/        # supplied documentation articles
data/index.json   # generated local index
```

Example commands would be `python -m docs_qa.cli --question "How do I reset my password?"` and `uvicorn docs_qa.api:app --reload`. The `/ask` endpoint would accept `{ "question": "..." }` and return `{ "answer": "...", "abstained": false, "sources": [...] }`.

If evaluation shows that lexical retrieval misses too many paraphrases, the retriever can be replaced behind the same interface with a hybrid BM25/embedding implementation. An optional LLM answerer can likewise be added after the answer policy without changing ingestion, provenance, or abstention contracts.

## Confidence and “I don’t know” behavior

The most important product behavior is safe abstention. A question should be answered only when there is strong lexical evidence that a retrieved passage addresses the same intent. A high overlap on generic words is not sufficient; exact domain phrases, title matches, and matching constraints/numbers carry more weight.

The threshold should be calibrated against the five supplied example questions, including at least one question whose answer is not covered. Tests should assert both the answer content and whether the assistant abstains. In production, borderline questions should be logged for review rather than silently lowering the threshold. A support escalation path can be added later.

## Trade-offs considered

**Keyword retrieval vs. embeddings.** Keyword retrieval is less tolerant of paraphrases, but it is transparent, cheap, deterministic, and appropriate for six short articles. Embeddings would improve semantic matching but add model/runtime costs, a dependency, and less obvious failure modes. I would measure failure cases before adding them.

**Extractive excerpts vs. LLM-generated answers.** Returning excerpts provides the strongest grounding guarantee and is sufficient for v1. An LLM can make answers more natural and combine passages, but it introduces hallucination, prompt-injection, and evaluation risk. If used, it remains downstream of retrieval and abstention, with citations and a strict “use only supplied context” contract.

**Single best passage vs. multiple passages.** One passage reduces conflicting evidence and makes abstention easier to reason about. Supporting multiple passages is useful when a procedure and its exception are split across chunks. V1 can retrieve several candidates but answer only when they are consistent; otherwise it should abstain.

**Synchronous re-indexing vs. a hosted search service.** An explicit local index is adequate for the seed dataset and keeps the implementation portable. A hosted/vector search system becomes worthwhile when the corpus, update frequency, traffic, or tenant count grows.

## Evaluation and operational plan

The initial test set will cover the five provided questions plus targeted cases for paraphrases, irrelevant questions, ambiguous terms, numeric limits, and conflicting/insufficient passages. Evaluation should track:

- answer correctness and citation/source correctness;
- abstention precision (how often the system refuses when it should);
- unsupported-claim rate (the highest-priority safety metric);
- retrieval hit rate for the expected article/chunk; and
- latency and index rebuild time.

For a production pilot, log the question, retrieved source IDs, scores, decision, latency, and user feedback while avoiding sensitive account data. Review abstained and negatively rated questions weekly to improve documentation or retrieval rules. Add regression tests for every discovered failure.

## Future work

With more time, data, or budget I would add a hybrid BM25/embedding retriever, reranking, document versioning, automatic ingestion, and a small evaluation harness with labeled support questions. I would also add tenant-aware access control, streaming or API deployment, rate limiting, observability dashboards, and human escalation. An LLM answer layer could then be evaluated against the extractive baseline using groundedness and abstention tests, not just perceived fluency.

The recommended delivery sequence is: ship deterministic retrieval and citations first, validate it against real support questions, then add semantic retrieval and/or generation only where measured failures justify the extra complexity.
