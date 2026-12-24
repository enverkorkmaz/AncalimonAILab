"""SQLite access for one Lab instance. No connections at import time."""
import json
import sqlite3


def connect(directory):
    directory.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(directory / "fleet.db")
    initialize(db)
    return db


def initialize(db):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, data TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS publications (id INTEGER PRIMARY KEY, data TEXT)")


def save_run(db, run, event):
    with db:
        db.execute("INSERT OR REPLACE INTO runs VALUES (?,?)", (run["id"], json.dumps(run)))


def save_publication(db, record):
    with db:
        db.execute("INSERT OR REPLACE INTO publications VALUES (?,?)", (record["id"], json.dumps(record)))
