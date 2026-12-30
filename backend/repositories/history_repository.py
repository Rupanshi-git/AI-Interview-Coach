"""Explicit local SQLite or configured PostgreSQL; no silent fallback."""
from contextlib import contextmanager
from datetime import datetime
import os
from pathlib import Path
import sqlite3

from backend.models.evaluation import DimensionScores, WEIGHTS
from backend.models.history import SavedInterview, SavedMetric

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "database" / "history_schema.sql"
DEFAULT_PATH = ROOT / "data" / "private" / "interview_history.sqlite3"

class HistoryStorageError(RuntimeError):
    """Safe, user-facing storage failure (never includes a connection string)."""

class HistoryRepository:
    def __init__(self, *, sqlite_path=None, postgres_dsn=None):
        if sqlite_path is not None and postgres_dsn is not None:
            raise ValueError("Select one database.")
        self.path = Path(sqlite_path) if sqlite_path is not None else DEFAULT_PATH
        self._dsn = postgres_dsn

    @classmethod
    def from_env(cls):
        mode = os.environ.get("COACH_HISTORY_BACKEND", "sqlite").strip().lower()
        if mode == "sqlite":
            return cls()
        if mode == "postgres":
            dsn = os.environ.get("COACH_DATABASE_URL", "").strip()
            if not dsn:
                raise HistoryStorageError("PostgreSQL selected. Set COACH_DATABASE_URL and restart Streamlit.")
            return cls(postgres_dsn=dsn)
        raise HistoryStorageError("Set COACH_HISTORY_BACKEND to sqlite or postgres.")

    @property
    def backend_label(self):
        return "PostgreSQL" if self._dsn is not None else "SQLite · local file"

    def _sql(self, statement):
        # Statements are static application strings; user input is always separate.
        return statement.replace("?", "%s") if self._dsn is not None else statement

    @contextmanager
    def _connection(self):
        connection = None
        try:
            if self._dsn is not None:
                try:
                    import psycopg
                except ImportError:
                    raise HistoryStorageError("Install requirements-postgres.txt to use PostgreSQL.") from None
                connection = psycopg.connect(self._dsn, connect_timeout=5)
            else:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                connection = sqlite3.connect(self.path, timeout=5)
                connection.execute("PRAGMA foreign_keys = ON")
            with connection.cursor() if self._dsn is not None else _sqlite_cursor(connection) as cursor:
                yield cursor
            connection.commit()
        except HistoryStorageError:
            if connection is not None:
                connection.rollback()
            raise
        except Exception:
            if connection is not None:
                try:
                    connection.rollback()
                except Exception:
                    pass
            raise HistoryStorageError("History database unavailable or invalid. Check its setup and retry.") from None
        finally:
            if connection is not None:
                connection.close()

    def initialize(self):
        try:
            statements = SCHEMA.read_text(encoding="utf-8").split(";")
        except OSError:
            raise HistoryStorageError("History schema file is missing.") from None
        with self._connection() as cur:
            for sql in statements:
                if sql.strip():
                    cur.execute(sql)

    def save(self, record):
        """Atomically insert or replace a snapshot with the same interview ID."""
        if not isinstance(record, SavedInterview):
            raise ValueError("A validated interview snapshot is required.")
        self.initialize()
        with self._connection() as cur:
            cur.execute(self._sql("""
                INSERT INTO coach_interviews
                (interview_id, completed_at, role, difficulty, interview_type, engine, question_engine, scoring_version)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(interview_id) DO UPDATE SET
                    completed_at=excluded.completed_at, role=excluded.role,
                    difficulty=excluded.difficulty, interview_type=excluded.interview_type,
                    engine=excluded.engine, question_engine=excluded.question_engine,
                    scoring_version=excluded.scoring_version
            """), (record.id, record.completed_at.isoformat(timespec="microseconds"),
                   record.role, record.difficulty, record.interview_type, record.engine,
                   record.question_engine, record.scoring_version))
            cur.execute(self._sql("DELETE FROM coach_answer_metrics WHERE interview_id = ?"), (record.id,))
            rows = []
            for metric in record.metrics:
                values = tuple(metric.scores.as_dict()[name] for name in WEIGHTS) if metric.scores else (None,) * 4
                rows.append((record.id, metric.number, metric.topic, metric.category, *values))
            cur.executemany(self._sql("""
                INSERT INTO coach_answer_metrics
                (interview_id, number, topic, category, concept_coverage, relevance, specificity, structure)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """), rows)

    def list_all(self):
        self.initialize()
        with self._connection() as cur:
            cur.execute("""
                SELECT i.interview_id, i.completed_at, i.role, i.difficulty, i.interview_type,
                       i.engine, i.question_engine, i.scoring_version,
                       m.number, m.topic, m.category, m.concept_coverage, m.relevance, m.specificity, m.structure
                FROM coach_interviews i LEFT JOIN coach_answer_metrics m ON i.interview_id = m.interview_id
                ORDER BY i.completed_at, i.interview_id, m.number
            """)
            rows = cur.fetchall()
        groups = {}
        try:
            for row in rows:
                header = tuple(row[:8])
                number, topic, category, *values = row[8:]
                if number is None or (any(v is None for v in values) and not all(v is None for v in values)):
                    raise ValueError("Invalid stored metrics.")
                scores = None if values[0] is None else DimensionScores(*values)
                groups.setdefault(header, []).append(SavedMetric(number, topic, category, scores))
            return tuple(SavedInterview(h[0], datetime.fromisoformat(h[1]), *h[2:], tuple(metrics))
                         for h, metrics in groups.items())
        except (ValueError, TypeError):
            raise HistoryStorageError("Saved history contains invalid data.") from None

    def delete(self, interview_id):
        self.initialize()
        with self._connection() as cur:
            cur.execute(self._sql("DELETE FROM coach_interviews WHERE interview_id = ?"), (interview_id,))
            return cur.rowcount > 0

@contextmanager
def _sqlite_cursor(connection):
    cursor = connection.cursor()
    try:
        yield cursor
    finally:
        cursor.close()
