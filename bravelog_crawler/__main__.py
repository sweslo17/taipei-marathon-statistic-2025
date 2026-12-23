"""Command line entry: poetry run python -m bravelog_crawler [--limit N]"""

import argparse
import sys
import time
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

from .config import ContestConfig
from .crawler import ContestCrawler
from .errors import CrawlStopped, DailyCapReached
from .http_client import PoliteHttpClient
from .keyword_planner import KeywordPlanner
from .search_client import SearchClient
from .store import CrawlStore, load_bibs

def _seconds_until_tomorrow() -> float:
    now = datetime.now()
    tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)
    return (tomorrow - now).total_seconds()


def main() -> int:
    parser = argparse.ArgumentParser(description="Polite BraveLog crawler (2026 Taipei Marathon)")
    parser.add_argument("--limit", type=int, help="stop after N saved runners (for a test run)")
    parser.add_argument("--daily-cap", type=int, help="maximum requests for each day (default: no cap)")
    parser.add_argument("--no-wait", action="store_true", help="exit at the daily cap, do not wait for the next day")
    args = parser.parse_args()

    base_dir = Path.cwd()
    config = ContestConfig.taipei_2026()
    if args.daily_cap:
        config = replace(config, politeness=replace(config.politeness, daily_request_cap=args.daily_cap))

    bibs = load_bibs(base_dir / config.bib_list_file, config.bib_width)
    store = CrawlStore(base_dir, config)
    http = PoliteHttpClient(config.politeness, store.requests_today(), store.count_request)
    planner = KeywordPlanner(bibs, config.max_search_results, config.min_keyword_length)
    crawler = ContestCrawler(config, bibs, store, http, SearchClient(http, config), planner)

    print(f"bibs: {len(bibs)}, done: {len(store.done)}, missing: {len(store.missing)}, "
          f"requests today: {http.requests_used_today}, daily cap: {config.politeness.daily_request_cap or 'none'}")
    while True:
        try:
            saved = crawler.run(limit=args.limit)
            print(f"finished. saved in this run: {saved}, total done: {len(store.done)}")
            return 0
        except DailyCapReached:
            if args.no_wait:
                print(f"daily cap reached. total done: {len(store.done)}. Run the same command tomorrow.")
                return 0
            wait = _seconds_until_tomorrow()
            print(f"daily cap reached. total done: {len(store.done)}. waiting {wait / 3600:.1f} hours.")
            time.sleep(wait)
            store.reset_requests_today()
            http.reset_budget()
        except CrawlStopped as stop:
            print(f"STOPPED: {stop}\ntotal done: {len(store.done)}. Find the cause before the next run.")
            return 2
        except KeyboardInterrupt:
            print(f"\ninterrupted. total done: {len(store.done)}. Run the same command to continue.")
            return 130


if __name__ == "__main__":
    sys.exit(main())
