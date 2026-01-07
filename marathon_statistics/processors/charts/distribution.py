"""
整體分布圖表處理器
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ...core.context import AnalysisContext
from ...utils.statistics_utils import calculate_statistics
from ...utils.time_utils import minutes_to_hmm
from ...utils.chart_utils import FontSizes
from .base_chart import BaseChartProcessor


class OverallDistributionProcessor(BaseChartProcessor):
    """整體完賽時間分布處理器"""

    name = "OverallDistribution"
    description = "繪製全體跑者完賽時間分布"
    filename = "overall_distribution.png"

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        df = context.df
        config = context.race_config
        use_chinese = context.use_chinese

        # 計算統計
        stats = calculate_statistics(df, "All Runners", config.distance_km)
        context.set_statistic('overall', stats.to_dict())

        # 繪製圖表
        fig, ax = plt.subplots(figsize=(14, 7))

        time_minutes = df['chip_time_seconds'] / 60
        bins = self.get_bins(context)

        ax.hist(time_minutes, bins=bins, edgecolor='black', alpha=0.7, color='steelblue')

        # 標記統計線
        mean_min = stats.mean_seconds / 60
        median_min = stats.median_seconds / 60
        q1_min = stats.q1_seconds / 60
        q3_min = stats.q3_seconds / 60

        ax.axvline(mean_min, color='red', linestyle='--', linewidth=2,
                   label=f'Mean: {stats.mean_time_str} ({stats.mean_pace}/km)')
        ax.axvline(median_min, color='green', linestyle='-.', linewidth=2,
                   label=f'Median: {stats.median_time_str} ({stats.median_pace}/km)')
        ax.axvline(q1_min, color='purple', linestyle=':', linewidth=2,
                   label=f'Q1 (Top 25%): {stats.q1_time_str} ({stats.q1_pace}/km)')
        ax.axvline(q3_min, color='orange', linestyle=':', linewidth=2,
                   label=f'Q3 (Bottom 25%): {stats.q3_time_str} ({stats.q3_pace}/km)')

        if use_chinese:
            ax.set_xlabel('完賽時間', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('人數', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'台北馬拉松 2025 - 全體跑者完賽時間分布（{config.name}）\n'
                f'(總人數: {stats.count:,}, 標準差: {stats.std_time_str}, CV: {stats.cv:.1f}%)',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )
        else:
            ax.set_xlabel('Finish Time', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('Count', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'Taipei Marathon 2025 - Overall Finish Time Distribution ({config.name_en})\n'
                f'(Total Runners: {stats.count:,}, Std: {stats.std_time_str}, CV: {stats.cv:.1f}%)',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )

        ax.legend(fontsize=FontSizes.LEGEND, loc='upper right')
        ax.grid(axis='y', alpha=0.3)
        ax.tick_params(axis='both', labelsize=FontSizes.TICK_LABEL)

        # X 軸標籤
        tick_positions = np.arange(config.time_min_minutes, config.time_max_minutes + 1, 30)
        tick_labels = [minutes_to_hmm(t) for t in tick_positions]
        ax.set_xticks(tick_positions)
        ax.set_xticklabels(tick_labels, fontsize=FontSizes.TICK_LABEL)
        ax.set_xlim(config.time_min_minutes, config.time_max_minutes)

        plt.tight_layout()
        return self.save_chart(fig, context)
