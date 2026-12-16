import sqlite3
import os

_conn = sqlite3.connect(os.environ["DB_PATH"], check_same_thread=False)
_conn.execute("PRAGMA journal_mode=DELETE")
_conn.execute("PRAGMA synchronous=FULL")


def record_event(kind, payload):
    """Appelée à chaque requête HTTP."""
    _conn.execute("INSERT INTO events(kind, payload) VALUES (?, ?)", (kind, payload))
    _conn.commit()  # une transaction par événement
