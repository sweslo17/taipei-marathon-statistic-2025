"""Plan the search keywords from the bib list. Pure logic, no network access."""

import heapq
from collections import defaultdict
from typing import Iterable, Iterator


class KeywordPlanner:
    """Finds a small set of keywords whose results cover all pending bibs.

    The search matches a part of the bib, and the page shows a limited number
    of results. The bib list tells how many results each keyword gives, so the
    planner uses only keywords that stay at or below that limit.
    """

    def __init__(self, bibs: Iterable[str], max_results: int, min_keyword_length: int):
        self._max_results = max_results
        matches: dict[str, set[str]] = defaultdict(set)
        for bib in bibs:
            for length in range(min_keyword_length, len(bib) + 1):
                for start in range(len(bib) - length + 1):
                    matches[bib[start:start + length]].add(bib)
        # A keyword with more matches than the limit can lose results.
        self._matches = {k: v for k, v in matches.items() if len(v) <= max_results}

    def expected_bibs(self, keyword: str) -> set[str]:
        return self._matches.get(keyword, set())

    def plan(self, pending: Iterable[str]) -> Iterator[str]:
        """Yield keywords, largest cover first (greedy set cover)."""
        uncovered = set(pending)
        heap = [(-len(bibs & uncovered), keyword) for keyword, bibs in self._matches.items()]
        heapq.heapify(heap)
        while uncovered and heap:
            negative_gain, keyword = heapq.heappop(heap)
            gain = len(self._matches[keyword] & uncovered)
            if gain == 0:
                continue
            if gain < -negative_gain:  # the stored gain is old, put it back
                heapq.heappush(heap, (-gain, keyword))
                continue
            uncovered -= self._matches[keyword]
            yield keyword
