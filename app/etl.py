"""Incremental ETL: pull users from the API and load active ones into Postgres.

Fetches the user payload from API_URL, keeps only items where ``active`` is
exactly true (a missing ``active`` key counts as inactive), casts id/score from
strings when needed, rounds score to 2 decimals, and inserts new records into
the ``users`` table. Already-processed ids are tracked in a JSON state file so
later runs only insert records that haven't been seen before. The INSERT uses
ON CONFLICT DO NOTHING so duplicates are also safe at the database level.

API_URL, the DB_* connection vars and STATE_FILE can all be overridden via the
environment.
"""

import json
import os
from pathlib import Path

import psycopg2
import requests

API_URL = os.environ.get("API_URL", "http://localhost:5000/api/users")
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "database": os.environ.get("DB_NAME", "etl_db"),
    "user": os.environ.get("DB_USER", "etl_user"),
    "password": os.environ.get("DB_PASSWORD", "etl_pass"),
}
STATE_FILE = Path(
    os.environ.get("STATE_FILE", str(Path(__file__).resolve().parent / "etl_state.json"))
)


def fetch_users():
    response = requests.get(API_URL, timeout=10)
    response.raise_for_status()
    return response.json()


def load_state():
    if STATE_FILE.exists():
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_state(processed_ids):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(list(processed_ids), f)


def run_etl():
    data = fetch_users()
    items = data.get("items", [])
    state = load_state()

    active_items = [
        item
        for item in items
        if item.get("active") is True and int(item["id"]) not in state
    ]

    if not active_items:
        return

    with psycopg2.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cur:
            for item in active_items:
                cur.execute(
                    "INSERT INTO users (id, name, score, created_at, active) "
                    "VALUES (%s, %s, %s, %s, %s) "
                    "ON CONFLICT (id) DO NOTHING",
                    (
                        int(item["id"]),
                        item["name"],
                        round(float(item["score"]), 2),
                        item["created_at"],
                        item.get("active", False),
                    ),
                )
                state.add(int(item["id"]))
        conn.commit()

    save_state(state)


if __name__ == "__main__":
    run_etl()
