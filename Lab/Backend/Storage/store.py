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


def recent(db):
    return [json.loads(row[0]) for row in db.execute("SELECT data FROM runs ORDER BY id DESC LIMIT 20")]


def save_run(db, run, event):
    with db:
        db.execute("INSERT OR REPLACE INTO runs VALUES (?,?)", (run["id"], json.dumps(run)))


def save_publication(db, record):
    with db:
        db.execute("INSERT OR REPLACE INTO publications VALUES (?,?)", (record["id"], json.dumps(record)))


def publication(db, rid):
    row = db.execute("SELECT data FROM publications WHERE id=?", (rid,)).fetchone()
    return json.loads(row[0]) if row else None
