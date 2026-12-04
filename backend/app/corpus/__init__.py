"""Loads the law corpus. Every clause has a stable section ID.

Corpus files are never edited. Amendments are stored separately and applied as an overlay.
"""
import json
from pathlib import Path

from app.models import Clause

CORPUS_FILE = Path(__file__).parent / "laws.json"
BACKGROUND_FILE = Path(__file__).parent / "background.json"
BACKGROUND_LABEL = "Background context, not a legal citation"


def load_corpus() -> dict[str, Clause]:
    """Return {section_id: Clause} from the corpus file."""
    rows = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))
    return {row["id"]: Clause(**row) for row in rows}


def apply_amendments(corpus: dict[str, Clause], amendments: list) -> dict[str, Clause]:
    """Return a NEW corpus with amended clause texts (overlay). The original is not changed."""
    result = dict(corpus)
    for amendment in amendments:
        old = result.get(amendment.section_id)
        if old is not None:
            result[amendment.section_id] = old.model_copy(update={"text": amendment.new_text, "amended": True})
    return result


def load_background() -> dict[str, str]:
    """Curated background notes, keyed by section ID (keys starting with '_' are metadata)."""
    data = json.loads(BACKGROUND_FILE.read_text(encoding="utf-8"))
    return {key: value for key, value in data.items() if not key.startswith("_")}
