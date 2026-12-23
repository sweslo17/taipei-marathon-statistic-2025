"""Parse the BraveLog search result page. Pure functions, no network access."""

import re
from dataclasses import dataclass
from typing import Optional

from bs4 import BeautifulSoup

ATHLETE_HREF = re.compile(r"/athlete/(\d+)/([^/?#\s]+)")


@dataclass(frozen=True)
class SearchHit:
    bib: str        # zero-padded, as the site shows it
    race_code: str  # MA / HM
    race_id: str
    url: str        # athlete page URL with the server-made token


def parse_csrf_token(html: str) -> Optional[str]:
    soup = BeautifulSoup(html, "html.parser")
    form = soup.find("form", id="searchForm")
    field = form.find("input", attrs={"name": "_token"}) if form else None
    return field.get("value") if field else None


def parse_search_results(html: str) -> list[SearchHit]:
    soup = BeautifulSoup(html, "html.parser")
    hits: dict[str, SearchHit] = {}
    for item in soup.find_all("div", class_="list-item"):
        link = item.find("a", href=ATHLETE_HREF)
        info = item.find("div", class_="detail-info")
        if not (link and info):
            continue
        spans = [s.text.strip() for s in info.find_all("span")]
        if len(spans) < 2:
            continue
        race_id = ATHLETE_HREF.search(link["href"]).group(1)
        hits[spans[0]] = SearchHit(bib=spans[0], race_code=spans[1], race_id=race_id, url=link["href"])
    return list(hits.values())
