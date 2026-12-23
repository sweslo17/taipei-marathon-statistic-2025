"""Parse one BraveLog athlete page. Pure functions, no network access."""

import json
import re
from typing import Optional, Sequence

from bs4 import BeautifulSoup

RECORD_PATTERN = re.compile(r"var record = ({.*?});", re.DOTALL)
START_CP_KEYS = ("-1", "0")  # Gun Start, Chip Start


def _to_float(value) -> float:
    """The site sends a number as a number or as text. Return 0 if it is not valid."""
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def _heading_text(soup: BeautifulSoup, css_class: str) -> Optional[str]:
    div = soup.find("div", class_=css_class)
    if div and div.find("h1"):
        return div.find("h1").text.strip()
    return None


def _extract_record(soup: BeautifulSoup) -> Optional[dict]:
    for script in soup.find_all("script"):
        if script.string and "var record =" in script.string:
            match = RECORD_PATTERN.search(script.string)
            if not match:
                return None
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
    return None


def _find_finish_node(cp_data: dict, finish_cp_keys: Optional[Sequence[str]]) -> Optional[dict]:
    """Return the finish checkpoint.

    With finish_cp_keys, the first key that exists is used.
    Without it, the checkpoint with the largest distance is used.
    """
    if finish_cp_keys:
        for key in finish_cp_keys:
            if cp_data.get(key):
                return cp_data[key]
        return None
    candidates = [v for k, v in cp_data.items() if k not in START_CP_KEYS]
    if not candidates:
        return None
    return max(candidates, key=lambda cp: _to_float(cp.get("CPAccumulate")))


def _start_delay(cp_data: dict) -> Optional[float]:
    gun, chip = cp_data.get("-1"), cp_data.get("0")
    if not (gun and chip):
        return None
    t_gun = _to_float(gun.get("unixtime"))
    t_start = _to_float(chip.get("unixtime"))
    if t_gun > 0 and t_start > 0:
        return round(t_start - t_gun, 1)
    return None


def _analyze_checkpoints(cp_data: dict, invalid_timestamp: float):
    """Return (last valid checkpoint name, its distance, anomalies)."""
    checkpoints = sorted(
        (
            {
                "name": info.get("CPName", ""),
                "distance": _to_float(info.get("CPAccumulate")),
                "is_valid": _to_float(info.get("unixTOD")) > invalid_timestamp,
            }
            for key, info in cp_data.items()
            if key not in START_CP_KEYS
        ),
        key=lambda cp: cp["distance"],
    )
    last_name, last_distance, last_idx, anomalies = None, 0, -1, []
    for i, cp in enumerate(checkpoints):
        if not cp["is_valid"]:
            continue
        if cp["distance"] > last_distance:
            last_distance, last_name = cp["distance"], cp["name"]
        if last_idx >= 0 and i > last_idx + 1:
            for j in range(last_idx + 1, i):
                if not checkpoints[j]["is_valid"]:
                    anomalies.append({
                        "type": "gap_then_recovery",
                        "missing_checkpoint": checkpoints[j]["name"],
                        "recovered_at": cp["name"],
                    })
        last_idx = i
    if float(last_distance).is_integer():
        last_distance = int(last_distance)
    return last_name, last_distance, anomalies


def parse_athlete_html(
    html: str,
    url: str,
    invalid_timestamp: float,
    finish_cp_keys: Optional[Sequence[str]] = None,
) -> dict:
    """Parse an athlete page into the record format of the JSONL data files."""
    soup = BeautifulSoup(html, "html.parser")
    data: dict = {"url": url}

    name = _heading_text(soup, "rank-card-athlete-name")
    if name is not None:
        data["name"] = name
    bib = _heading_text(soup, "rank-card-athlete-number")
    if bib is not None:
        data["bib"] = bib

    # The class name has a spelling error on the site ('detial').
    detail_div = soup.find("div", class_="rank-card-detial")
    if detail_div:
        spans = [s.text.strip() for s in detail_div.find_all("span")]
        # [0] race, [1] category, [2] country, [3] gender
        for index, key in ((1, "category"), (2, "country"), (3, "gender")):
            if len(spans) > index:
                data[key] = spans[index]

    grades_div = soup.find("div", class_="rank-card-grades")
    if grades_div:
        grades = grades_div.find_all("p", class_="grade")
        if len(grades) >= 1:
            data["official_time_str"] = grades[0].text.strip()
        if len(grades) >= 2:
            data["net_time_str"] = grades[1].text.strip()

    record = _extract_record(soup)
    if not record:
        data["is_dnf"] = True
        data["finish_status"] = "NO_DATA"
        data["has_timing_anomaly"] = False
        return data

    data["raw_record"] = record
    is_dnf = data.get("official_time_str") in ("00:00:00", "", None)
    data["is_dnf"] = is_dnf
    data["finish_status"] = "DNF" if is_dnf else "FINISHED"

    cp_data = record.get("cp")
    if not cp_data:
        return data

    finish_node = _find_finish_node(cp_data, finish_cp_keys)
    if finish_node:
        chip_time = _to_float(finish_node.get("chip_time"))
        data["chip_time_seconds"] = chip_time if chip_time > 0 else None
        if not data.get("net_time_str"):
            cumulative = finish_node.get("cumulativeTime", "")
            if cumulative and not cumulative.startswith("-"):
                data["net_time_str"] = cumulative

    delay = _start_delay(cp_data)
    if delay is not None:
        data["start_delay_seconds"] = delay

    last_name, last_distance, anomalies = _analyze_checkpoints(cp_data, invalid_timestamp)
    if is_dnf and last_name:
        data["last_valid_checkpoint"] = last_name
        data["last_valid_distance"] = last_distance
    data["has_timing_anomaly"] = bool(anomalies)
    if anomalies:
        data["timing_anomaly_details"] = anomalies
    return data
