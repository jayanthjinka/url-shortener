import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent.parent / "urls.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    return connection


def create_table():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS url_mappings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_code TEXT NOT NULL UNIQUE,
                original_url TEXT NOT NULL
            )
        """)

        connection.commit()

    finally:
        connection.close()


def save_url(short_code, original_url):
    connection = get_connection()

    try:
        connection.execute(
            "INSERT INTO url_mappings (short_code, original_url) VALUES (?, ?)",
            (short_code, original_url)
        )
        connection.commit()

    finally:
        connection.close()


def get_original_url(short_code):
    connection = get_connection()

    try:
        result = connection.execute(
            "SELECT original_url FROM url_mappings WHERE short_code = ?",
            (short_code,)
        ).fetchone()

        if result:
            return result[0]

        return None

    finally:
        connection.close()
