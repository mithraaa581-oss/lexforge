"""One storage interface for the whole app.

Locally (and by default on Catalyst AppSail) we use SQLite. Anything that wants to store
runs or amendments goes through `get_storage()`, so a different backend (e.g. Catalyst
Data Store) can be plugged in later without touching the rest of the code.
"""
import os
from pathlib import Path

from app.storage.base import Storage
from app.storage.sqlite_storage import SQLiteStorage  # noqa: F401 (re-exported)

_storage: Storage | None = None


def _default_db_path() -> Path:
    # On Catalyst AppSail only /tmp is guaranteed to be writable.
    if os.getenv("DATA_DIR"):
        base = Path(os.environ["DATA_DIR"])
    elif os.getenv("X_ZOHO_CATALYST_LISTEN_PORT"):
        base = Path("/tmp/lexforge")
    else:
        base = Path(__file__).resolve().parents[2] / "data"
    base.mkdir(parents=True, exist_ok=True)
    return base / "lexforge.sqlite3"


def get_storage() -> Storage:
    global _storage
    if _storage is None:
        _storage = SQLiteStorage(_default_db_path())
    return _storage
