"""SQLite storage: each run is stored as one JSON document."""
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

from app.models import Amendment, Run
from app.storage.base import Storage


class SQLiteStorage(Storage):
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()   # the pipeline runs in background threads
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created_at TEXT, data TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS amendments "
                       "(id TEXT PRIMARY KEY, run_id TEXT, created_at TEXT, data TEXT)")

    @contextmanager
    def _connect(self):
        """Open a connection, commit on success, and always close it."""
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def save_run(self, run: Run) -> None:
        with self.lock, self._connect() as db:
            db.execute("INSERT OR REPLACE INTO runs (id, created_at, data) VALUES (?, ?, ?)",
                       (run.id, run.created_at, run.model_dump_json()))

    def get_run(self, run_id: str) -> Run | None:
        with self._connect() as db:
            row = db.execute("SELECT data FROM runs WHERE id = ?", (run_id,)).fetchone()
        return Run.model_validate_json(row[0]) if row else None

    def list_runs(self, limit: int = 50) -> list[Run]:
        with self._connect() as db:
            rows = db.execute("SELECT data FROM runs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [Run.model_validate_json(r[0]) for r in rows]

    def add_amendment(self, amendment: Amendment) -> None:
        with self.lock, self._connect() as db:
            db.execute("INSERT INTO amendments (id, run_id, created_at, data) VALUES (?, ?, ?, ?)",
                       (amendment.id, amendment.run_id, amendment.created_at, amendment.model_dump_json()))

    def list_amendments(self, run_id: str) -> list[Amendment]:
        with self._connect() as db:
            rows = db.execute("SELECT data FROM amendments WHERE run_id = ? ORDER BY created_at",
                              (run_id,)).fetchall()
        return [Amendment.model_validate_json(r[0]) for r in rows]
