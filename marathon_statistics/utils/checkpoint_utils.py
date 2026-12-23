"""
檢查點與分段定義工具
Checkpoint and Segment Definitions
"""

from typing import TypedDict


class SegmentDefinition(TypedDict):
    """分段定義類型"""
    id: str
    name: str
    start_km: float
    end_km: float
    distance: int  # 公尺


# 檢查點順序（1-11）
CP_ORDER: list[str] = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11']

# 檢查點 ID 到名稱映射
CP_MAPPING: dict[str, str] = {
    '1': '5k',
    '2': '10k',
    '3': '15k',
    '4': '20k',
    '5': '21k',
    '6': '25k',
    '7': '26.8k',
    '8': '30k',
    '9': '35k',
    '10': '40k',
    '11': 'finish'
}

# 檢查點距離（公里）
CP_DISTANCES: dict[str, float] = {
    '5k': 5.0,
    '10k': 10.0,
    '15k': 15.0,
    '20k': 20.0,
    '21k': 21.097,
    '25k': 25.0,
    '26.8k': 26.8,
    '30k': 30.0,
    '35k': 35.0,
    '40k': 40.0,
    'finish': 42.195
}

# 全馬分段定義
SEGMENTS: list[SegmentDefinition] = [
    {'id': '1', 'name': '0-5K', 'start_km': 0, 'end_km': 5, 'distance': 5000},
    {'id': '2', 'name': '5-10K', 'start_km': 5, 'end_km': 10, 'distance': 5000},
    {'id': '3', 'name': '10-15K', 'start_km': 10, 'end_km': 15, 'distance': 5000},
    {'id': '4', 'name': '15-20K', 'start_km': 15, 'end_km': 20, 'distance': 5000},
    {'id': '5', 'name': '20-21K', 'start_km': 20, 'end_km': 21.097, 'distance': 1097},
    {'id': '6', 'name': '21-25K', 'start_km': 21.097, 'end_km': 25, 'distance': 3903},
    {'id': '7', 'name': '25-26.8K', 'start_km': 25, 'end_km': 26.8, 'distance': 1800},
    {'id': '8', 'name': '26.8-30K', 'start_km': 26.8, 'end_km': 30, 'distance': 3200},
    {'id': '9', 'name': '30-35K', 'start_km': 30, 'end_km': 35, 'distance': 5000},
    {'id': '10', 'name': '35-40K', 'start_km': 35, 'end_km': 40, 'distance': 5000},
    {'id': '11', 'name': '40-FINISH', 'start_km': 40, 'end_km': 42.195, 'distance': 2195},
]

# 全馬總距離
FULL_MARATHON_DISTANCE_KM: float = 42.195

# 半馬總距離
HALF_MARATHON_DISTANCE_KM: float = 21.0975


def get_cp_name_by_id(cp_id: str) -> str | None:
    """根據 ID 取得檢查點名稱"""
    return CP_MAPPING.get(cp_id)


def get_cp_distance(cp_name: str) -> float | None:
    """根據檢查點名稱取得距離（公里）"""
    return CP_DISTANCES.get(cp_name)


def get_segment_by_id(segment_id: str) -> SegmentDefinition | None:
    """根據 ID 取得分段定義"""
    for seg in SEGMENTS:
        if seg['id'] == segment_id:
            return seg
    return None


def get_segment_midpoint(segment: SegmentDefinition) -> float:
    """計算分段的中點距離（公里）"""
    return (segment['start_km'] + segment['end_km']) / 2


def get_all_segment_midpoints() -> list[float]:
    """取得所有分段的中點距離列表"""
    return [get_segment_midpoint(seg) for seg in SEGMENTS]


def normalize_chip_times(raw_record: dict | None) -> dict | None:
    """
    將各檢查點的 chip_time 統一為數字（就地修改並回傳）

    BraveLog 自 2026 台北馬起，部分 chip_time 以文字回傳（例如 "1500.5"）。
    無法轉換的文字視為沒有感應資料（None）。
    """
    if not isinstance(raw_record, dict):
        return raw_record

    for checkpoint in (raw_record.get('cp') or {}).values():
        chip_time = checkpoint.get('chip_time')
        if isinstance(chip_time, str):
            try:
                checkpoint['chip_time'] = float(chip_time)
            except ValueError:
                checkpoint['chip_time'] = None
    return raw_record
