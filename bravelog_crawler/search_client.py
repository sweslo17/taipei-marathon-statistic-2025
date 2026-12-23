"""Use the public search form of a contest."""

from .config import ContestConfig
from .errors import CrawlStopped, SessionExpired
from .http_client import PoliteHttpClient
from .search_parser import SearchHit, parse_csrf_token, parse_search_results


class SearchClient:
    def __init__(self, http: PoliteHttpClient, config: ContestConfig):
        self._http = http
        self._config = config
        self._csrf_token: str | None = None

    def _open_session(self) -> None:
        html = self._http.get(self._config.list_url)
        self._csrf_token = parse_csrf_token(html)
        if not self._csrf_token:
            raise CrawlStopped("the search form has no CSRF token. The page format is different.")

    def search(self, keyword: str) -> list[SearchHit]:
        if not self._csrf_token:
            self._open_session()
        try:
            html = self._post(keyword)
        except SessionExpired:
            self._open_session()  # one new session, then one more try
            try:
                html = self._post(keyword)
            except SessionExpired as error:
                raise CrawlStopped("the site rejected a new session") from error
        return parse_search_results(html)

    def _post(self, keyword: str) -> str:
        return self._http.post(
            self._config.search_url,
            data={"_token": self._csrf_token, "keyword": keyword},
            referer=self._config.list_url,
        )
