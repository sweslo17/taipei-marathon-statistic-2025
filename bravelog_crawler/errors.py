"""Errors that the crawler raises."""


class CrawlStopped(Exception):
    """The crawl must stop now. The crawler does not try another method."""


class DailyCapReached(CrawlStopped):
    """The request count for today is at the cap."""


class PageNotFound(Exception):
    """The site returned 404 for one page."""


class SessionExpired(Exception):
    """The site rejected the CSRF token (HTTP 419)."""
