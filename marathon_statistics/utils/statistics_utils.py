"""
統計計算工具函數
"""

import pandas as pd

from ..models.statistics import StatisticsResult
from .time_utils import seconds_to_time_str, calculate_pace


def calculate_statistics(
    df: pd.DataFrame,
    group_name: str = "All Runners",
    distance_km: float = 42.195,
) -> StatisticsResult:
    """
    計算統計資料

    Args:
        df: 資料 DataFrame（需包含 chip_time_seconds 欄位）
        group_name: 分組名稱
        distance_km: 距離（公里），用於計算配速

    Returns:
        StatisticsResult 物件
    """
    chip_times = df['chip_time_seconds']
    mean_time = chip_times.mean()
    median_time = chip_times.median()
    # 只有 1 人時樣本標準差是 NaN，視為沒有離散
    std_time = chip_times.std() if len(chip_times) > 1 else 0.0
    q1_time = chip_times.quantile(0.25)
    q3_time = chip_times.quantile(0.75)
    cv = (std_time / mean_time) * 100 if mean_time > 0 else 0

    return StatisticsResult(
        group=group_name,
        count=len(df),
        mean_seconds=mean_time,
        mean_time_str=seconds_to_time_str(mean_time),
        mean_pace=calculate_pace(mean_time, distance_km),
        median_seconds=median_time,
        median_time_str=seconds_to_time_str(median_time),
        median_pace=calculate_pace(median_time, distance_km),
        std_seconds=std_time,
        std_time_str=seconds_to_time_str(std_time),
        cv=cv,
        q1_seconds=q1_time,
        q1_time_str=seconds_to_time_str(q1_time),
        q1_pace=calculate_pace(q1_time, distance_km),
        q3_seconds=q3_time,
        q3_time_str=seconds_to_time_str(q3_time),
        q3_pace=calculate_pace(q3_time, distance_km),
    )
