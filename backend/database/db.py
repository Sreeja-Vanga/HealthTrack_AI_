"""Database access. MySQL by default (mysql-connector-python); DB_BACKEND=sqlite is used by the test suite.
All queries are parameterized (%s placeholders; translated to ? for SQLite)."""
import os, sqlite3
from contextlib import contextmanager
from pathlib import Path

class DatabaseUnavailable(Exception):
    pass

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS symptoms (symptom_id INTEGER PRIMARY KEY AUTOINCREMENT, symptom_name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS predictions (prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS prediction_symptoms (id INTEGER PRIMARY KEY AUTOINCREMENT,
  prediction_id INTEGER NOT NULL REFERENCES predictions(prediction_id) ON DELETE CASCADE,
  symptom_id INTEGER NOT NULL REFERENCES symptoms(symptom_id));
CREATE TABLE IF NOT EXISTS prediction_results (result_id INTEGER PRIMARY KEY AUTOINCREMENT,
  prediction_id INTEGER NOT NULL REFERENCES predictions(prediction_id) ON DELETE CASCADE,
  condition_name TEXT NOT NULL, model_score REAL NOT NULL, `rank` INTEGER NOT NULL);
"""

def _backend():
    return os.getenv("DB_BACKEND", "mysql").lower()

class Conn:
    def __init__(self):
        self.sqlite = _backend() == "sqlite"
        try:
            if self.sqlite:
                self.raw = sqlite3.connect(os.getenv("SQLITE_PATH", "healthtrack.db"))
                self.raw.row_factory = sqlite3.Row
                self.raw.execute("PRAGMA foreign_keys=ON")
            else:
                import mysql.connector
                self.raw = mysql.connector.connect(
                    host=os.getenv("DB_HOST", "localhost"), port=int(os.getenv("DB_PORT", "3306")),
                    user=os.getenv("DB_USER", "healthtrack"), password=os.getenv("DB_PASSWORD", ""),
                    database=os.getenv("DB_NAME", "healthtrack"), connection_timeout=5)
                cur = self.raw.cursor(); cur.execute("SET time_zone = '+00:00'"); cur.close()
        except Exception as e:
            raise DatabaseUnavailable(str(e)) from e

    def _sql(self, sql):
        return sql.replace("%s", "?") if self.sqlite else sql

    def q(self, sql, params=(), one=False):
        cur = self.raw.cursor() if self.sqlite else self.raw.cursor(dictionary=True)
        cur.execute(self._sql(sql), tuple(params))
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return (rows[0] if rows else None) if one else rows

    def x(self, sql, params=()):
        cur = self.raw.cursor()
        cur.execute(self._sql(sql), tuple(params))
        last = cur.lastrowid
        cur.close()
        return last

    def commit(self): self.raw.commit()
    def rollback(self): self.raw.rollback()
    def close(self): self.raw.close()

@contextmanager
def connection():
    """Yields a connection; commits on success, rolls back on error (transaction)."""
    c = Conn()
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()

def init_db(symptom_names):
    """Create tables when using SQLite and make sure the symptom catalogue is seeded."""
    with connection() as c:
        if c.sqlite:
            c.raw.executescript(SQLITE_SCHEMA)
        migrate(c)
        existing = {r["symptom_name"] for r in c.q("SELECT symptom_name FROM symptoms")}
        for name in symptom_names:
            if name not in existing:
                c.x("INSERT INTO symptoms (symptom_name) VALUES (%s)", (name,))

def iso(v):
    if v is None: return None
    if hasattr(v, "isoformat"): return v.isoformat() + "Z"
    return str(v).replace(" ", "T") + "Z"

# ---- Migrations (idempotent; work on MySQL and SQLite) -------------------------------------------------
NEW_PREDICTION_COLUMNS = [  # (name, mysql type, sqlite type)
    ("input_text", "TEXT NULL", "TEXT"),
    ("route", "VARCHAR(20) NOT NULL DEFAULT 'xgboost_only'", "TEXT NOT NULL DEFAULT 'xgboost_only'"),
    ("emergency_level", "VARCHAR(12) NOT NULL DEFAULT 'none'", "TEXT NOT NULL DEFAULT 'none'"),
    ("analysis_json", "LONGTEXT NULL", "TEXT"),
]

def _columns(c, table):
    if c.sqlite: return {r["name"] for r in c.q(f"PRAGMA table_info({table})")}
    return {r["COLUMN_NAME"] for r in c.q("SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s", (table,))}

def migrate(c):
    """001_hybrid_analysis: add hybrid-analysis columns to `predictions`. Existing rows are kept; they default to route 'xgboost_only'."""
    have = _columns(c, "predictions")
    for name, my, lite in NEW_PREDICTION_COLUMNS:
        if name not in have:
            c.raw.cursor().execute(f"ALTER TABLE predictions ADD COLUMN {name} {lite if c.sqlite else my}")
