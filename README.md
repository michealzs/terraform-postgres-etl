# Postgres ETL Pipeline

A small Python ETL that pulls user records from a JSON API and loads the
active ones into Postgres. Loads are incremental: a local state file remembers
which records have already been processed, so repeat runs only insert new ones.

All source lives under `app/`.

## What it does

- `app/setup_db.py` creates a `users` table:
  - `id` integer primary key
  - `name` text
  - `score` numeric(10,2)
  - `created_at` timestamp without time zone
  - `active` boolean
- `app/etl.py` fetches the payload from the API (default
  `http://localhost:5000/api/users`), which returns a top-level `source` field
  and an `items` array. For each item it:
  - keeps only records where `active` is exactly `true` (a missing `active` key
    is treated as inactive),
  - casts `id` and `score` from strings when they arrive as strings,
  - rounds `score` to 2 decimal places,
  - inserts new records with `ON CONFLICT (id) DO NOTHING` so duplicates are
    safe even at the database level.
- `app/mock_api.py` is a tiny Flask server that serves
  `app/data/api_payload.json` at `/api/users`, so the pipeline runs end to end
  without any external dependency.

## How the incremental state works

After a successful run, `etl.py` writes the set of processed `id`s to
`app/etl_state.json` (a JSON list of integers). On the next run it loads that
set and skips any item whose id is already present, so only newly-added active
records get inserted. The DB upsert is a second layer of protection: even if the
state file is deleted, re-running the ETL will not create duplicate rows.

Delete `app/etl_state.json` to force a full re-process from scratch.

## Requirements

- Python 3.11+
- Docker (for the local Postgres) or your own Postgres reachable at the
  configured connection params
- Python packages in `app/requirements.txt` (`flask`, `psycopg2-binary`,
  `requests`)

## Setup

```bash
cd app
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

## Start Postgres

A `docker-compose.yml` is provided that starts Postgres with the `etl_db`
database and `etl_user` / `etl_pass` credentials on port 5432:

```bash
cd app
docker compose up -d
```

Wait until it is healthy (the compose file has a healthcheck):

```bash
docker compose ps
```

If you prefer to use an existing Postgres, skip compose and point the scripts at
it with the env vars below.

## Run the pipeline

In one terminal, start the mock API:

```bash
cd app
python mock_api.py
```

In another terminal (with the venv activated), create the table and run the ETL:

```bash
cd app
python setup_db.py
python etl.py
```

Run `python etl.py` a second time to confirm incremental behavior: nothing new
is inserted because every active id is already in `etl_state.json`.

Check the loaded rows:

```bash
docker compose exec postgres psql -U etl_user -d etl_db -c "SELECT * FROM users ORDER BY id;"
```

With the bundled payload you should see three active users (ids 1, 3, 4). Bob
(id 2) is inactive and Eve (id 5) has no `active` key, so both are skipped.

## Configuration

Every connection setting has a sane default and can be overridden via the
environment:

| Variable      | Default                          | Used by                  |
|---------------|----------------------------------|--------------------------|
| `API_URL`     | `http://localhost:5000/api/users`| `etl.py`                 |
| `DB_HOST`     | `localhost`                      | `setup_db.py`, `etl.py`  |
| `DB_PORT`     | `5432`                           | `setup_db.py`, `etl.py`  |
| `DB_NAME`     | `etl_db`                         | `setup_db.py`, `etl.py`  |
| `DB_USER`     | `etl_user`                       | `setup_db.py`, `etl.py`  |
| `DB_PASSWORD` | `etl_pass`                       | `setup_db.py`, `etl.py`  |
| `STATE_FILE`  | `app/etl_state.json`             | `etl.py`                 |
| `API_PAYLOAD` | `app/data/api_payload.json`      | `mock_api.py`            |
| `API_PORT`    | `5000`                           | `mock_api.py`            |

To point the ETL at a real API instead of the mock, set `API_URL` to its
`/api/users` endpoint; the response must have the same `{"source": ..., "items":
[...]}` shape.

## Tear down

```bash
cd app
docker compose down -v
```
