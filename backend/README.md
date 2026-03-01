# TaskFlow Backend (Flask)

## Stack

- Flask (REST API)
- SQLAlchemy ORM
- Alembic migrations
- Pydantic schemas
- pytest

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Environment variables:

- `DATABASE_URL` (default: `sqlite:///taskflow.db`)

Example Postgres:

```bash
export DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/taskflow
```

## Migrations

```bash
alembic upgrade head
```

## Tests

```bash
pytest -q
```
