"""Общий кэш протоколов MTGame и результатов расчётов в SQLite"""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

DATABASE = Path(__file__).resolve().parents[1] / ".abl-cache.sqlite3"
FORMULA_VERSION = 2


def week_start():
    day = datetime.now(ZoneInfo("Europe/Moscow")).date()
    return (day - timedelta(days=day.weekday())).isoformat()


def cached(key, load, generation=""):
    key = json.dumps(key)
    with closing(sqlite3.connect(DATABASE, timeout=30)) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS cache (
            key TEXT PRIMARY KEY, generation TEXT NOT NULL, payload TEXT NOT NULL)""")
        row = db.execute("SELECT payload FROM cache WHERE key=? AND generation=?",
                         (key, generation)).fetchone()
        if row:
            return json.loads(row[0])
        value = load()
        with db:
            db.execute("""INSERT INTO cache VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET generation=excluded.generation, payload=excluded.payload
                WHERE excluded.generation >= cache.generation""", (key, generation, json.dumps(value)))
        return value


def missing_games(base_url, game_ids):
    with closing(sqlite3.connect(DATABASE)) as db:
        return [game_id for game_id in game_ids if not db.execute(
            "SELECT 1 FROM cache WHERE key=?", (json.dumps((base_url, "game", game_id)),)
        ).fetchone()]
