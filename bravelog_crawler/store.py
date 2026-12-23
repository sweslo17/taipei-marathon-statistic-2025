"""File storage for the crawl: bib list, results, progress."""

import csv
import json
from datetime import date
from pathlib import Path

from .config import ContestConfig


def load_bibs(path: Path, bib_width: int) -> dict[str, str]:
    """Return {zero-padded bib: race code} from the bib CSV."""
    with open(path, newline="", encoding="utf-8") as f:
        return {row["bib"].zfill(bib_width): row["race"] for row in csv.DictReader(f)}


class CrawlStore:
    """Appends results and remembers which bibs are done."""

    def __init__(self, base_dir: Path, config: ContestConfig):
        self._base_dir = base_dir
        self._config = config
        self._state_dir = base_dir / config.state_dir
        self._state_dir.mkdir(parents=True, exist_ok=True)
        self._done_file = self._state_dir / "done_bibs.txt"
        self._missing_file = self._state_dir / "missing_bibs.txt"
        self._budget_file = self._state_dir / "request_budget.json"
        self.done = self._read_set(self._done_file)
        self.missing = self._read_set(self._missing_file)

    @staticmethod
    def _read_set(path: Path) -> set[str]:
        if not path.exists():
            return set()
        return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}

    @staticmethod
    def _append_line(path: Path, text: str) -> None:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")

    def is_handled(self, bib: str) -> bool:
        return bib in self.done or bib in self.missing

    def save_runner(self, race_code: str, bib: str, data: dict) -> None:
        line = json.dumps(data, ensure_ascii=False)
        self._append_line(self._config.data_path(self._base_dir, race_code), line)
        self._append_line(self._done_file, bib)
        self.done.add(bib)

    def mark_missing(self, bib: str) -> None:
        """The site has no page for this bib (for example: did not start)."""
        self._append_line(self._missing_file, bib)
        self.missing.add(bib)

    def requests_today(self) -> int:
        if not self._budget_file.exists():
            return 0
        state = json.loads(self._budget_file.read_text(encoding="utf-8"))
        return state["count"] if state.get("date") == date.today().isoformat() else 0

    def count_request(self) -> int:
        """Add one request to the count of today and return the new count."""
        count = self.requests_today() + 1
        self._record_requests_today(count)
        return count

    def reset_requests_today(self) -> None:
        self._record_requests_today(0)

    def _record_requests_today(self, count: int) -> None:
        self._budget_file.write_text(
            json.dumps({"date": date.today().isoformat(), "count": count}), encoding="utf-8"
        )
