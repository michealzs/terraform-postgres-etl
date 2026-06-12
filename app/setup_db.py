"""Create the users table in Postgres.

Connection parameters default to the local etl_db / etl_user setup but can be
overridden with the DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD env vars.
"""

import os

import psycopg2

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "database": os.environ.get("DB_NAME", "etl_db"),
    "user": os.environ.get("DB_USER", "etl_user"),
    "password": os.environ.get("DB_PASSWORD", "etl_pass"),
}


def create_table():
    with psycopg2.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    score NUMERIC(10,2),
                    created_at TIMESTAMP,
                    active BOOLEAN
                )
            """)
        conn.commit()


if __name__ == "__main__":
    create_table()
