# Solstice Docs Q&A Agent

This is a retrieval-first documentation agent based on `SOLUTION_DESIGN.md`. It answers from `data/docs/docs.json` and abstains when the evidence is weak.

## Run the CLI

No dependencies are required for the baseline:

```powershell
python -m docs_qa.cli "What is the export limit?"
python -m docs_qa.cli "Can I change the company logo?"
python -m docs_qa.cli --reindex "How often am I billed?"
```

The first command builds `data/index.json` from `data/docs/docs.json`. Replace `data/docs` with a customer's directory containing a `docs.json` file using `--docs PATH`.

## Run the API

Install the optional API dependencies and start FastAPI:

```powershell
python -m pip install -e ".[api]"
uvicorn docs_qa.api:app --reload
```

Then call `POST /ask` with `{ "question": "What is the export limit?" }`. `GET /health` provides a health check.

## Test

```powershell
python -m unittest discover -s tests -v
```

## Limitations

- The baseline uses lexical retrieval and may miss heavily paraphrased questions.
- The source documents are a local JSON file with a `docs` array; there is no authentication, multi-tenancy, document versioning, or admin UI.
- The baseline deliberately does not use an LLM. A grounded generation layer can be added after retrieval and the abstention decision.
