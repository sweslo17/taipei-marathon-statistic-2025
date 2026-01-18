"""
時間轉換工具函數
"""


def seconds_to_time_str(seconds: float, short: bool = False) -> str:
    """
    將秒數轉換為時間格式字串

    Args:
        seconds: 秒數
        short: 是否使用短格式 (H:MM)，預設為 False (HH:MM:SS)

    Returns:
        格式化的時間字串
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    if short:
        return f"{hours}:{minutes:02d}"
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def minutes_to_hmm(minutes: float) -> str:
    """
    將分鐘數轉換為 H:MM 格式

    Args:
        minutes: 分鐘數

    Returns:
        格式化的時間字串
    """
    hours = int(minutes // 60)
    mins = int(minutes % 60)
    return f"{hours}:{mins:02d}"


def calculate_pace(seconds: float, distance_km: float = 42.195) -> str:
    """
    計算配速 (min/km)

    Args:
        seconds: 完賽時間（秒）
        distance_km: 距離（公里）

    Returns:
        配速字串（MM:SS 格式）
    """
    pace_seconds = seconds / distance_km
    minutes = int(pace_seconds // 60)
    secs = int(pace_seconds % 60)
    return f"{minutes}:{secs:02d}"
