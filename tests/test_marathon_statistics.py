"""Tests for the data rules that the 2026 Taipei Marathon data needs."""

import pandas as pd

from marathon_statistics.utils.checkpoint_utils import normalize_chip_times
from marathon_statistics.utils.statistics_utils import calculate_statistics


def test_text_chip_time_becomes_a_number():
    record = {"cp": {"1": {"chip_time": "1500.5"}, "2": {"chip_time": 3000}, "3": {"chip_time": None}}}
    cp = normalize_chip_times(record)["cp"]
    assert [cp[k]["chip_time"] for k in "123"] == [1500.5, 3000, None]


def test_invalid_text_chip_time_becomes_none():
    assert normalize_chip_times({"cp": {"1": {"chip_time": "--"}}})["cp"]["1"]["chip_time"] is None


def test_missing_record_is_accepted():
    assert normalize_chip_times(None) is None
    assert normalize_chip_times({"cp": None}) == {"cp": None}


def test_group_of_one_runner_has_zero_spread():
    stats = calculate_statistics(pd.DataFrame({"chip_time_seconds": [15000.0]}), "one")
    assert (stats.count, stats.std_seconds, stats.cv) == (1, 0.0, 0.0)
    assert stats.std_time_str == "00:00:00"
