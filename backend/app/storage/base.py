"""The storage interface every backend must implement."""
from abc import ABC, abstractmethod

from app.models import Amendment, Run


class Storage(ABC):
    @abstractmethod
    def save_run(self, run: Run) -> None: ...

    @abstractmethod
    def get_run(self, run_id: str) -> Run | None: ...

    @abstractmethod
    def list_runs(self, limit: int = 50) -> list[Run]: ...

    # Amendments are stored as overlays, separate from the corpus files (never edited).
    @abstractmethod
    def add_amendment(self, amendment: Amendment) -> None: ...

    @abstractmethod
    def list_amendments(self, run_id: str) -> list[Amendment]: ...
