"""Crawl one contest: search each bib, then read each athlete page."""

from typing import Callable, Optional

from .athlete_parser import parse_athlete_html
from .config import ContestConfig
from .errors import CrawlStopped, PageNotFound
from .http_client import PoliteHttpClient
from .keyword_planner import KeywordPlanner
from .search_client import SearchClient
from .search_parser import SearchHit
from .store import CrawlStore

MAX_CONSECUTIVE_FAILURES = 5


class ContestCrawler:
    def __init__(
        self,
        config: ContestConfig,
        bibs: dict[str, str],
        store: CrawlStore,
        http: PoliteHttpClient,
        search: SearchClient,
        planner: KeywordPlanner,
        log: Callable[[str], None] = print,
    ):
        self._config = config
        self._bibs = bibs
        self._store = store
        self._http = http
        self._search = search
        self._planner = planner
        self._log = log
        self._consecutive_failures = 0

    def run(self, limit: Optional[int] = None) -> int:
        """Crawl the bibs that are not handled. Return the number of saved runners."""
        saved = 0
        # Phase 1: keywords that return many runners in one search.
        for keyword in self._planner.plan(self._pending()):
            if limit is not None and saved >= limit:
                return saved
            expected = self._planner.expected_bibs(keyword)
            if all(self._store.is_handled(bib) for bib in expected):
                continue
            hits = self._search.search(keyword)
            saved += self._fetch_new(hits)
            if len(hits) < self._config.max_search_results:
                # The page showed all results, so the other bibs have no record.
                self._mark_missing(expected - {hit.bib for hit in hits})
        # Phase 2: one exact search for each bib that is still open.
        for bib in self._pending():
            if limit is not None and saved >= limit:
                return saved
            hits = self._search.search(bib)
            saved += self._fetch_new(hits)
            if not self._has(hits, bib):
                self._mark_missing({bib})
        return saved

    def _pending(self) -> list[str]:
        return sorted(bib for bib in self._bibs if not self._store.is_handled(bib))

    def _fetch_new(self, hits: list[SearchHit]) -> int:
        return sum(
            self._fetch_runner(hit)
            for hit in hits
            if hit.bib in self._bibs and not self._store.is_handled(hit.bib)
        )

    def _mark_missing(self, bibs: set[str]) -> None:
        for bib in sorted(bibs):
            if not self._store.is_handled(bib):
                self._log(f"  - {bib}: the search has no result")
                self._store.mark_missing(bib)

    @staticmethod
    def _has(hits: list[SearchHit], bib: str) -> bool:
        return any(hit.bib == bib for hit in hits)

    def _fetch_runner(self, hit: SearchHit) -> int:
        try:
            html = self._http.get(hit.url, referer=self._config.list_url)
        except PageNotFound:
            self._note_failure(f"{hit.bib}: athlete page returned 404")
            return 0
        data = parse_athlete_html(html, hit.url, self._config.invalid_timestamp)
        if data.get("bib") != hit.bib:
            self._note_failure(f"{hit.bib}: the page shows bib {data.get('bib')!r}")
            return 0
        # The token in the URL changes on each search, so the URL is not an ID.
        data["url"] = f"{self._config.base_url}/athlete/{hit.race_id}/{hit.bib}"
        data["race_id"] = hit.race_id
        data["race_code"] = hit.race_code
        self._store.save_runner(hit.race_code, hit.bib, data)
        self._consecutive_failures = 0
        self._log(f"  + {hit.bib} {hit.race_code} {data.get('finish_status')}")
        return 1

    def _note_failure(self, message: str) -> None:
        self._log(f"  ! {message}")
        self._consecutive_failures += 1
        if self._consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
            raise CrawlStopped(f"{MAX_CONSECUTIVE_FAILURES} failures in a row. Last: {message}")
