"""Write a progress snapshot of the crawl: python -m bravelog_crawler.progress OUT.json

Each run adds one row to the history file and writes all rows to OUT.json.
This module reads local files only. It sends no request to the site.
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from .config import ContestConfig
from .store import load_bibs

HISTORY_FILE = "progress_history.jsonl"
LOG_FILE = "data/crawl_2026.log"
PROCESS_PATTERN = "python -m bravelog_crawler$"


def _count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    with open(path, encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def _is_running() -> bool:
    result = subprocess.run(["pgrep", "-f", PROCESS_PATTERN], capture_output=True, text=True)
    return bool(result.stdout.strip())


def _log_facts(log_path: Path) -> tuple[int, str]:
    """Return (failure count, last control line) from the crawl log."""
    failures, last_control = 0, ""
    if log_path.exists():
        with open(log_path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("  !"):
                    failures += 1
                elif line.strip() and not line.startswith("  "):
                    last_control = line.strip()
    return failures, last_control


def _state(running: bool, last_control: str, done: int, missing: int, total: int) -> str:
    if done + missing >= total or last_control.startswith("finished"):
        return "finished"
    if last_control.startswith("STOPPED"):
        return "stopped"
    if not running:
        return "not_running"
    if last_control.startswith("daily cap reached"):
        return "waiting"
    return "running"


def take_snapshot(base_dir: Path, config: ContestConfig) -> dict:
    state_dir = base_dir / config.state_dir
    total = len(load_bibs(base_dir / config.bib_list_file, config.bib_width))
    done = _count_lines(state_dir / "done_bibs.txt")
    missing = _count_lines(state_dir / "missing_bibs.txt")
    failures, last_control = _log_facts(base_dir / LOG_FILE)
    budget_file = state_dir / "request_budget.json"
    budget = json.loads(budget_file.read_text()) if budget_file.exists() else {}
    today = datetime.now().date().isoformat()
    return {
        "at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "done": done,
        "ma": _count_lines(config.data_path(base_dir, "MA")),
        "hm": _count_lines(config.data_path(base_dir, "HM")),
        "missing": missing,
        "failures": failures,
        "requests_today": budget.get("count", 0) if budget.get("date") == today else 0,
        "daily_cap": config.politeness.daily_request_cap,
        "total": total,
        "state": _state(_is_running(), last_control, done, missing, total),
    }


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    base_dir, config = Path.cwd(), ContestConfig.taipei_2026()
    history = base_dir / config.state_dir / HISTORY_FILE
    with open(history, "a", encoding="utf-8") as f:
        f.write(json.dumps(take_snapshot(base_dir, config)) + "\n")
    rows = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines() if line.strip()]
    meta = [{"label": "Source", "value": "Local crawl state files, written by bravelog_crawler/progress.py"}]
    Path(sys.argv[1]).write_text(json.dumps({"rows": rows, "meta": meta}), encoding="utf-8")
    print(json.dumps(rows[-1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
