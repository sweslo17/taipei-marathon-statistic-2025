import json

import pytest

from bravelog_crawler.athlete_parser import parse_athlete_html
from bravelog_crawler.config import ContestConfig, PolitenessPolicy
from bravelog_crawler.crawler import ContestCrawler
from bravelog_crawler.errors import CrawlStopped, DailyCapReached, PageNotFound, SessionExpired
from bravelog_crawler.http_client import PoliteHttpClient
from bravelog_crawler.keyword_planner import KeywordPlanner
from bravelog_crawler.search_parser import SearchHit, parse_csrf_token, parse_search_results
from bravelog_crawler.store import CrawlStore, load_bibs

INVALID_TS = 1000.0


def athlete_html(official="03:32:13", cp=None, bib="008123"):
    cp = cp if cp is not None else {
        "-1": {"CPName": "Gun Start", "CPAccumulate": 0, "unixTOD": 2000.0, "unixtime": 2000.0, "chip_time": 0},
        "0": {"CPName": "Start", "CPAccumulate": 0, "unixTOD": 2078.0, "unixtime": 2078.0, "chip_time": 0},
        "1": {"CPName": "5k", "CPAccumulate": 5000, "unixTOD": 3400.0, "chip_time": 1400.0},
        "11": {"CPName": "FINISH", "CPAccumulate": 42195, "unixTOD": 14700.0, "chip_time": 12654.8,
               "cumulativeTime": "03:30:55"},
    }
    record = "" if cp is False else f"<script>var record = {json.dumps({'cp': cp})};</script>"
    return f"""<html><body>
    <div class="rank-card-athlete-name"><h1>王*明</h1></div>
    <div class="rank-card-athlete-number"><h1>{bib}</h1></div>
    <div class="rank-card-detial"><span>MA</span><span>男30-39歲</span><span>TPE</span><span>男</span></div>
    <div class="rank-card-grades"><p class="grade">{official}</p><p class="grade">03:30:55</p></div>
    {record}</body></html>"""


def search_html(rows, token="csrf123"):
    items = "".join(
        f"""<div class="fl-wrap list-item"><a href="https://bravelog.tw/athlete/{race_id}/tok{bib}" class="w-100">
        <div class="detail-info"><span>{bib}</span><span>{code}</span><span>cat</span></div></a>
        <a href="https://bravelog.tw/athlete/{race_id}/tok{bib}"></a></div>"""
        for bib, code, race_id in rows
    )
    return f'<form id="searchForm"><input type="hidden" name="_token" value="{token}"></form>{items}'


class TestAthleteParser:
    def test_finished_runner(self):
        data = parse_athlete_html(athlete_html(), "u", INVALID_TS)
        assert data["bib"] == "008123" and data["name"] == "王*明"
        assert (data["category"], data["country"], data["gender"]) == ("男30-39歲", "TPE", "男")
        assert data["finish_status"] == "FINISHED" and data["is_dnf"] is False
        assert data["chip_time_seconds"] == 12654.8
        assert data["start_delay_seconds"] == 78.0
        assert data["has_timing_anomaly"] is False

    def test_dnf_runner_keeps_last_valid_checkpoint(self):
        cp = {
            "1": {"CPName": "5k", "CPAccumulate": 5000, "unixTOD": 3400.0, "chip_time": 1400.0},
            "11": {"CPName": "FINISH", "CPAccumulate": 42195, "unixTOD": 0, "chip_time": -5},
        }
        data = parse_athlete_html(athlete_html(official="00:00:00", cp=cp), "u", INVALID_TS)
        assert data["finish_status"] == "DNF"
        assert data["chip_time_seconds"] is None
        assert (data["last_valid_checkpoint"], data["last_valid_distance"]) == ("5k", 5000)

    def test_gap_then_recovery_is_an_anomaly(self):
        cp = {
            "1": {"CPName": "5k", "CPAccumulate": 5000, "unixTOD": 3400.0},
            "2": {"CPName": "10k", "CPAccumulate": 10000, "unixTOD": 0},
            "3": {"CPName": "FINISH", "CPAccumulate": 21097, "unixTOD": 9000.0, "chip_time": 7000.0},
        }
        data = parse_athlete_html(athlete_html(cp=cp), "u", INVALID_TS)
        assert data["has_timing_anomaly"] is True
        assert data["timing_anomaly_details"][0]["missing_checkpoint"] == "10k"
        assert data["chip_time_seconds"] == 7000.0  # finish = largest distance

    def test_numbers_as_text(self):
        cp = {
            "1": {"CPName": "5k", "CPAccumulate": 5000, "unixTOD": 3400.0, "chip_time": "1400.5"},
            "11": {"CPName": "FINISH", "CPAccumulate": 42195, "unixTOD": 9000.0, "chip_time": "7873.671"},
        }
        data = parse_athlete_html(athlete_html(cp=cp), "u", INVALID_TS)
        assert data["chip_time_seconds"] == 7873.671

    def test_explicit_finish_keys(self):
        data = parse_athlete_html(athlete_html(), "u", INVALID_TS, finish_cp_keys=("99", "11"))
        assert data["chip_time_seconds"] == 12654.8

    def test_page_without_record(self):
        data = parse_athlete_html(athlete_html(cp=False), "u", INVALID_TS)
        assert data["finish_status"] == "NO_DATA" and data["is_dnf"] is True


class TestSearchParser:
    def test_hits_and_token(self):
        html = search_html([("008123", "MA", "1832"), ("018123", "HM", "1833")])
        assert parse_csrf_token(html) == "csrf123"
        hits = parse_search_results(html)
        assert [(h.bib, h.race_code, h.race_id) for h in hits] == [("008123", "MA", "1832"), ("018123", "HM", "1833")]
        assert hits[0].url.endswith("/athlete/1832/tok008123")

    def test_empty_page(self):
        assert parse_search_results("<p>你想找哪一位選手呢？</p>") == []
        assert parse_csrf_token("<p></p>") is None


class TestKeywordPlanner:
    def test_one_keyword_covers_bibs_with_a_common_part(self):
        planner = KeywordPlanner(["008123", "018123", "028123"], max_results=14, min_keyword_length=2)
        plan = list(planner.plan(["008123", "018123", "028123"]))
        assert len(plan) == 1
        assert planner.expected_bibs(plan[0]) == {"008123", "018123", "028123"}

    def test_keywords_over_the_result_limit_are_not_used(self):
        bibs = [f"0012{i:02d}" for i in range(20)]
        planner = KeywordPlanner(bibs, max_results=10, min_keyword_length=2)
        plan = list(planner.plan(bibs))
        assert all(len(planner.expected_bibs(k)) <= 10 for k in plan)
        assert set().union(*(planner.expected_bibs(k) for k in plan)) == set(bibs)
        assert len(plan) == 2  # "00120" and "00121"

    def test_plan_covers_only_pending_bibs(self):
        planner = KeywordPlanner(["000001", "000002", "999999"], max_results=14, min_keyword_length=2)
        plan = list(planner.plan(["999999"]))
        assert len(plan) == 1 and "999999" in planner.expected_bibs(plan[0])


class FakeResponse:
    def __init__(self, status_code=200, text="ok"):
        self.status_code, self.text, self.history = status_code, text, []


class FakeSession:
    def __init__(self, responses):
        self.responses, self.headers, self.calls = list(responses), {}, []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return self.responses.pop(0)


def make_http(responses, cap=100):
    policy = PolitenessPolicy(min_delay_seconds=6, max_delay_seconds=10, daily_request_cap=cap)
    sleeps = []
    session = FakeSession(responses)
    return PoliteHttpClient(policy, session=session, sleep=sleeps.append), session, sleeps


class TestPoliteHttpClient:
    def test_waits_before_each_request_and_uses_one_user_agent(self):
        http, session, sleeps = make_http([FakeResponse(), FakeResponse()])
        http.get("a"), http.get("b")
        assert len(sleeps) == 2 and all(6 <= s <= 10 for s in sleeps)
        assert session.headers["User-Agent"] == PolitenessPolicy().user_agent
        assert http.requests_used_today == 2

    @pytest.mark.parametrize("status", [403, 429, 503, 500])
    def test_stops_when_the_site_refuses(self, status):
        http, session, _ = make_http([FakeResponse(status), FakeResponse()])
        with pytest.raises(CrawlStopped):
            http.get("a")
        assert len(session.calls) == 1  # no retry

    def test_stops_on_challenge_page(self):
        http, _, _ = make_http([FakeResponse(200, "<title>Just a moment...</title>")])
        with pytest.raises(CrawlStopped):
            http.get("a")

    def test_404_and_419_have_their_own_errors(self):
        http, _, _ = make_http([FakeResponse(404), FakeResponse(419)])
        with pytest.raises(PageNotFound):
            http.get("a")
        with pytest.raises(SessionExpired):
            http.get("a")

    def test_daily_cap(self):
        http, session, _ = make_http([FakeResponse(), FakeResponse()], cap=1)
        http.get("a")
        with pytest.raises(DailyCapReached):
            http.get("b")
        assert len(session.calls) == 1

    def test_no_daily_cap_by_default(self):
        policy = PolitenessPolicy()
        assert policy.daily_request_cap is None
        http = PoliteHttpClient(policy, requests_used_today=10**6,
                                session=FakeSession([FakeResponse()]), sleep=lambda _: None)
        http.get("a")

    def test_count_comes_from_the_store(self):
        counts = iter([1, 2, 1])  # the third request is on a new day
        http = PoliteHttpClient(PolitenessPolicy(), count_request=lambda: next(counts),
                                session=FakeSession([FakeResponse()] * 3), sleep=lambda _: None)
        http.get("a"), http.get("b"), http.get("c")
        assert http.requests_used_today == 1


class FakeSearch:
    def __init__(self, results):
        self.results, self.keywords = results, []

    def search(self, keyword):
        self.keywords.append(keyword)
        return list(self.results.get(keyword, []))


class FakeHttp:
    def __init__(self, pages):
        self.pages, self.urls = pages, []

    def get(self, url, referer=None):
        self.urls.append(url)
        if url not in self.pages:
            raise PageNotFound(url)
        return self.pages[url]


def hit(bib, code="MA", race_id="1832"):
    return SearchHit(bib=bib, race_code=code, race_id=race_id, url=f"https://x/{bib}")


@pytest.fixture
def config():
    return ContestConfig(
        contest_uid="1", data_files={"MA": "ma.jsonl", "HM": "hm.jsonl"},
        bib_list_file="bibs.csv", state_dir="state", invalid_timestamp=INVALID_TS,
    )


def make_crawler(tmp_path, config, bibs, search_results, pages):
    store = CrawlStore(tmp_path, config)
    search, http = FakeSearch(search_results), FakeHttp(pages)
    planner = KeywordPlanner(bibs, config.max_search_results, config.min_keyword_length)
    crawler = ContestCrawler(config, bibs, store, http, search, planner, log=lambda _: None)
    return crawler, store, search, http


class TestContestCrawler:
    def test_one_search_saves_all_hits_and_skips_them_later(self, tmp_path, config):
        bibs = {"008123": "MA", "018123": "HM"}
        both = [hit("008123"), hit("018123", "HM", "1833"), hit("999999")]
        pages = {"https://x/008123": athlete_html(bib="008123"), "https://x/018123": athlete_html(bib="018123")}
        crawler, store, search, http = make_crawler(tmp_path, config, bibs, {}, pages)
        keyword = next(crawler._planner.plan(bibs))
        search.results[keyword] = both

        assert crawler.run() == 2
        assert search.keywords == [keyword]           # one search for two runners
        assert len(http.urls) == 2                    # the bib that is not in the list is not read
        ma = json.loads((tmp_path / "ma.jsonl").read_text())
        assert ma["bib"] == "008123" and ma["race_id"] == "1832"
        assert ma["url"] == "https://bravelog.tw/athlete/1832/008123"
        assert json.loads((tmp_path / "hm.jsonl").read_text())["bib"] == "018123"

        crawler2, _, search2, _ = make_crawler(tmp_path, config, bibs, {keyword: both}, pages)
        assert crawler2.run() == 0 and search2.keywords == []  # resume: nothing to do

    def test_bib_without_result_is_missing_when_the_page_is_not_full(self, tmp_path, config):
        bibs = {"008123": "MA", "018123": "MA"}
        pages = {"https://x/008123": athlete_html(bib="008123")}
        crawler, store, search, _ = make_crawler(tmp_path, config, bibs, {}, pages)
        keyword = next(crawler._planner.plan(bibs))
        search.results[keyword] = [hit("008123")]

        assert crawler.run() == 1
        assert search.keywords == [keyword]           # no second search
        assert store.missing == {"018123"}

    def test_full_page_leads_to_an_exact_search(self, tmp_path, config):
        bibs = {"008123": "MA", "018123": "MA"}
        pages = {"https://x/008123": athlete_html(bib="008123"), "https://x/018123": athlete_html(bib="018123")}
        crawler, store, search, _ = make_crawler(tmp_path, config, bibs, {}, pages)
        keyword = next(crawler._planner.plan(bibs))
        full_page = [hit("008123")] + [hit(f"9{i:05d}") for i in range(config.max_search_results - 1)]
        search.results.update({keyword: full_page, "018123": [hit("018123")]})

        assert crawler.run() == 2
        assert search.keywords == [keyword, "018123"] and store.missing == set()

    def test_limit(self, tmp_path, config):
        bibs = {"111111": "MA", "222222": "MA"}
        results = {"11": [hit("111111")], "22": [hit("222222")]}
        pages = {"https://x/111111": athlete_html(bib="111111"), "https://x/222222": athlete_html(bib="222222")}
        crawler, store, _, _ = make_crawler(tmp_path, config, bibs, results, pages)
        assert crawler.run(limit=1) == 1 and len(store.done) == 1

    def test_stops_after_failures_in_a_row(self, tmp_path, config):
        bibs = {str(i) * 6: "MA" for i in range(1, 7)}
        results = {str(i) * 2: [hit(str(i) * 6)] for i in range(1, 7)}
        crawler, _, _, _ = make_crawler(tmp_path, config, bibs, results, pages={})
        with pytest.raises(CrawlStopped):
            crawler.run()


def test_load_bibs_pads_to_six_digits(tmp_path):
    path = tmp_path / "bibs.csv"
    path.write_text("race,bib\nMA,1\nHM,14002\n")
    assert load_bibs(path, 6) == {"000001": "MA", "014002": "HM"}
