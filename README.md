# AI Ticket Triage

Full stack support ticket app with a scikit-learn TF-IDF / Naive Bayes classifier, FastAPI backend, SQLite persistence, and responsive browser UI. The bundled training examples make it work without API keys. The sample model is a demo; retrain with real labeled tickets before production use.

## Run

```bash
python -m venv .venv
# Activate the virtual environment for your shell
pip install -r requirements.txt
uvicorn app:app --reload
```

Open http://localhost:8000. API documentation: http://localhost:8000/docs.

## Features

- Submit tickets and predict account, billing, technical, or general category.
- Store predictions and confidence in SQLite.
- Resolve and reopen tickets.

## API

`GET /api/tickets`, `POST /api/tickets`, `PATCH /api/tickets/{id}`.
