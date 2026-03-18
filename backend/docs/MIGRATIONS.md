# Migrations

Session Ledger now includes Alembic scaffolding and an initial migration.

## Planned workflow

From the `backend/` directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
alembic upgrade head
uvicorn app.main:app --reload
```

## Current state

- `alembic/` contains the migration environment
- `alembic/versions/0001_initial_schema.py` creates:
  - `projects`
  - `sessions`
  - `events`
  - `summaries`

For the moment the app still calls `create_all()` at startup for convenience. Once the local workflow is stable, that should be removed and migrations should become the only schema path.
