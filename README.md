# AI Ticket Triage

Full stack support ticket app with a Naive Bayes text classifier, Python HTTP backend, SQLite persistence, and responsive browser UI. It uses only Python's standard library. The bundled training examples make it work without API keys. The sample model is a demo; retrain with real labeled tickets before production use.

## Run

```bash
python app.py
```

Open http://localhost:8000. Requires Python 3.10 or newer.

## Features

- Submit tickets and predict account, billing, technical, or general category.
- Store predictions and confidence in SQLite.
- Resolve and reopen tickets.

## API

`GET /api/tickets`, `POST /api/tickets`, `PATCH /api/tickets/{id}`.
