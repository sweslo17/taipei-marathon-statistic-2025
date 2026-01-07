"""
圖表共用工具函數
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from .time_utils import minutes_to_hmm


# 字體大小設定（適合手機閱讀）
class FontSizes:
    """圖表字體大小設定"""
    TITLE = 16          # 主標題
    SUBTITLE = 14       # 副標題
    AXIS_LABEL = 14     # 軸標籤
    TICK_LABEL = 12     # 刻度標籤
    LEGEND = 12         # 圖例
    ANNOTATION = 11     # 註解文字
    PIE_LABEL = 12      # 圓餅圖標籤
    PIE_PCT = 11        # 圓餅圖百分比


def setup_chinese_font() -> bool:
    """
    嘗試設定支援中文的字型

    Returns:
        是否成功設定中文字型
    """
    chinese_fonts = [
        'Arial Unicode MS',
        'PingFang TC',
        'Heiti TC',
        'Microsoft JhengHei',
        'STHeiti',
        'SimHei',
    ]

    from matplotlib import font_manager
    available_fonts = {f.name for f in font_manager.fontManager.ttflist}

    for font in chinese_fonts:
        if font in available_fonts:
            plt.rcParams['font.family'] = font
            plt.rcParams['axes.unicode_minus'] = False
            print(f"使用中文字型: {font}")
            return True

    print("警告: 未找到支援中文的字型，將使用預設字型")
    return False


def get_fixed_bins(time_min: int, time_max: int, bin_size: int) -> np.ndarray:
    """
    取得固定的時間區間 bins

    Args:
        time_min: 最小時間（分鐘）
        time_max: 最大時間（分鐘）
        bin_size: 區間大小（分鐘）

    Returns:
        bins 陣列
    """
    return np.arange(time_min, time_max + bin_size, bin_size)


def get_histogram_data(times_minutes: pd.Series, bins: np.ndarray) -> np.ndarray:
    """
    取得直方圖資料

    Args:
        times_minutes: 時間資料（分鐘）
        bins: 區間邊界

    Returns:
        各區間的計數
    """
    clipped_times = times_minutes.clip(lower=bins[0], upper=bins[-1])
    counts, _ = np.histogram(clipped_times, bins=bins)
    return counts


def get_x_ticks(bins: np.ndarray, interval: int = 30) -> tuple[np.ndarray, list[str]]:
    """
    取得 X 軸刻度位置和標籤

    Args:
        bins: 區間邊界
        interval: 標籤間隔（分鐘），預設 30 分鐘

    Returns:
        (刻度位置, 刻度標籤)
    """
    time_min = bins[0]
    time_max = bins[-1]
    bin_size = bins[1] - bins[0]

    tick_minutes = np.arange(time_min, time_max + 1, interval)
    tick_indices = (tick_minutes - time_min) / bin_size
    tick_labels = [minutes_to_hmm(m) for m in tick_minutes]

    return tick_indices, tick_labels


def add_statistics_lines(
    ax: plt.Axes,
    stats: dict,
    bins: np.ndarray,
    use_chinese: bool = True,
) -> None:
    """
    在圖表上添加統計線（Mean, Median, Q1, Q3）

    Args:
        ax: matplotlib Axes
        stats: 統計資料字典（需包含 mean_seconds, median_seconds, q1_seconds, q3_seconds）
        bins: 區間邊界
        use_chinese: 是否使用中文標籤
    """
    bin_size = bins[1] - bins[0]

    mean_idx = (stats['mean_seconds'] / 60 - bins[0]) / bin_size
    median_idx = (stats['median_seconds'] / 60 - bins[0]) / bin_size
    q1_idx = (stats['q1_seconds'] / 60 - bins[0]) / bin_size
    q3_idx = (stats['q3_seconds'] / 60 - bins[0]) / bin_size

    ax.axvline(mean_idx, color='red', linestyle='--', linewidth=2)
    ax.axvline(median_idx, color='green', linestyle='-.', linewidth=2)
    ax.axvline(q1_idx, color='purple', linestyle=':', linewidth=2)
    ax.axvline(q3_idx, color='orange', linestyle=':', linewidth=2)


def create_statistics_legend(use_chinese: bool = True):
    """
    建立統計線的圖例元素

    Args:
        use_chinese: 是否使用中文標籤

    Returns:
        圖例元素列表
    """
    from matplotlib.lines import Line2D

    return [
        Line2D([0], [0], color='red', linestyle='--', linewidth=2,
               label='平均' if use_chinese else 'Mean'),
        Line2D([0], [0], color='green', linestyle='-.', linewidth=2,
               label='中位數' if use_chinese else 'Median'),
        Line2D([0], [0], color='purple', linestyle=':', linewidth=2,
               label='Q1 (前25%)' if use_chinese else 'Q1 (Top 25%)'),
        Line2D([0], [0], color='orange', linestyle=':', linewidth=2,
               label='Q3 (後25%)' if use_chinese else 'Q3 (Bottom 25%)'),
    ]
