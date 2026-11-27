"""Opens the connection to PostgreSQL."""

import os
import psycopg
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")


def get_connection():
    """Open and return a new connection to the PostgreSQL database.

    The host, database name, user and password are read from
    database/.env. Use it with "with get_connection() as conn:" so the
    changes are saved (commit) and the connection is closed afterwards.
    """
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )