"""Crawl settings. This module holds data only."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class PolitenessPolicy:
    """Limits that keep the load on the site low."""

    min_delay_seconds: float = 3.0
    max_delay_seconds: float = 5.0
    # None = no daily cap. The delay before each request still applies.
    daily_request_cap: Optional[int] = None
    request_timeout_seconds: float = 20.0
    network_retries: int = 2
    retry_wait_seconds: float = 60.0
    # One fixed value. The crawler does not rotate the User-Agent.
    user_agent: str = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )


@dataclass(frozen=True)
class ContestConfig:
    """One contest on BraveLog."""

    contest_uid: str
    # Race code in the bib list (MA, HM) -> output JSONL file.
    data_files: dict[str, str]
    bib_list_file: str
    state_dir: str
    # Checkpoint times at or before this value are not valid (race day 00:00).
    invalid_timestamp: float
    base_url: str = "https://bravelog.tw"
    bib_width: int = 6
    # The search page shows at most this many results (measured on the site).
    max_search_results: int = 20
    min_keyword_length: int = 2
    politeness: PolitenessPolicy = field(default_factory=PolitenessPolicy)

    @property
    def list_url(self) -> str:
        return f"{self.base_url}/contest/list/{self.contest_uid}"

    @property
    def search_url(self) -> str:
        return f"{self.base_url}/contest/search/{self.contest_uid}"

    def data_path(self, base_dir: Path, race_code: str) -> Path:
        return base_dir / self.data_files[race_code]

    @classmethod
    def taipei_2026(cls) -> "ContestConfig":
        return cls(
            contest_uid="2026122001",
            data_files={
                "MA": "data/2026_taipei_marathon.jsonl",
                "HM": "data/2026_taipei_half_marathon.jsonl",
            },
            bib_list_file="data/bibs_2026.csv",
            state_dir="data/crawl_state_2026",
            invalid_timestamp=1797696000,  # 2026-12-20 00:00 Asia/Taipei
        )
