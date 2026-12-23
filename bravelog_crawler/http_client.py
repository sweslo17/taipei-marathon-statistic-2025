"""HTTP client that keeps the load on the site low and stops on a block."""

import random
import time
from typing import Callable, Optional

import requests

from .config import PolitenessPolicy
from .errors import CrawlStopped, DailyCapReached, PageNotFound, SessionExpired

BLOCK_STATUS_CODES = (403, 429, 503)
CHALLENGE_MARKERS = ("Just a moment...", "cf-challenge", "Attention Required!")


class PoliteHttpClient:
    """One session, one request at a time, a delay before each request.

    The client stops the crawl when the site refuses a request.
    It does not change identity and does not try to pass a block.
    """

    def __init__(
        self,
        policy: PolitenessPolicy,
        requests_used_today: int = 0,
        count_request: Optional[Callable[[], int]] = None,
        session: Optional[requests.Session] = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self._policy = policy
        self._used = requests_used_today
        self._count_in_store = count_request
        self._sleep = sleep
        self._session = session or requests.Session()
        self._session.headers.update({
            "User-Agent": policy.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
        })

    @property
    def requests_used_today(self) -> int:
        return self._used

    def cap_reached(self) -> bool:
        cap = self._policy.daily_request_cap
        return cap is not None and self._used >= cap

    def reset_budget(self) -> None:
        self._used = 0

    def get(self, url: str, referer: Optional[str] = None) -> str:
        return self._send("GET", url, referer=referer)

    def post(self, url: str, data: dict, referer: Optional[str] = None) -> str:
        return self._send("POST", url, referer=referer, data=data)

    def _send(self, method: str, url: str, referer: Optional[str], data: Optional[dict] = None) -> str:
        if self.cap_reached():
            raise DailyCapReached("daily request cap reached")
        headers = {"Referer": referer} if referer else {}
        last_error: Optional[Exception] = None
        for attempt in range(self._policy.network_retries + 1):
            self._sleep(random.uniform(self._policy.min_delay_seconds, self._policy.max_delay_seconds))
            self._count_request()
            try:
                response = self._session.request(
                    method, url, data=data, headers=headers,
                    timeout=self._policy.request_timeout_seconds,
                )
            except requests.RequestException as error:
                last_error = error
                self._sleep(self._policy.retry_wait_seconds * (attempt + 1))
                continue
            for _ in response.history:  # each redirect is one more request to the site
                self._count_request()
            return self._check(response, url)
        raise CrawlStopped(f"network error after retries: {last_error}")

    def _count_request(self) -> None:
        # The store owns the date, so its count starts from zero on a new day.
        self._used = self._count_in_store() if self._count_in_store else self._used + 1

    @staticmethod
    def _check(response: requests.Response, url: str) -> str:
        status = response.status_code
        if status in BLOCK_STATUS_CODES:
            raise CrawlStopped(f"the site refused the request (HTTP {status}): {url}")
        if status == 404:
            raise PageNotFound(url)
        if status == 419:
            raise SessionExpired(url)
        if status != 200:
            raise CrawlStopped(f"unexpected HTTP {status}: {url}")
        if any(marker in response.text[:3000] for marker in CHALLENGE_MARKERS):
            raise CrawlStopped(f"the site showed a challenge page: {url}")
        return response.text
