"""
性別分組圖表處理器
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ...core.context import AnalysisContext
from ...utils.statistics_utils import calculate_statistics
from ...utils.chart_utils import get_histogram_data, FontSizes
from .base_chart import BaseChartProcessor


class GenderComparisonProcessor(BaseChartProcessor):
    """性別分組比較處理器"""

    name = "GenderComparison"
    description = "繪製性別分組比較圖"
    filename = "gender_comparison.png"

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        df = context.df
        config = context.race_config
        use_chinese = context.use_chinese

        genders = ['男', '女']
        gender_stats = {}

        for gender in genders:
            gender_df = df[df['gender'] == gender]
            stats = calculate_statistics(gender_df, gender, config.distance_km)
            gender_stats[gender] = stats.to_dict()

        context.set_statistic('gender', gender_stats)

        # 繪製圖表
        bins = self.get_bins(context)

        gender_counts = {}
        for gender in genders:
            times = df[df['gender'] == gender]['chip_time_seconds'] / 60
            gender_counts[gender] = get_histogram_data(times, bins)

        fig, axes = plt.subplots(len(genders), 1, figsize=(14, 4 * len(genders)), sharex=True)

        colors = {'男': 'steelblue', '女': 'coral'}
        x = np.arange(len(bins) - 1)

        for i, gender in enumerate(genders):
            ax = axes[i]
            stats = gender_stats[gender]
            ax.bar(x, gender_counts[gender], color=colors[gender], alpha=0.8,
                   edgecolor='black', linewidth=0.5)

            self.add_stat_lines(ax, stats, bins, use_chinese)

            if use_chinese:
                title = f"{gender} (n={stats['count']:,}, 標準差: {stats['std_time_str']}, CV: {stats['cv']:.1f}%)"
                subtitle = (f"平均: {stats['mean_time_str']} ({stats['mean_pace']}/km) | "
                           f"中位數: {stats['median_time_str']} ({stats['median_pace']}/km) | "
                           f"Q1: {stats['q1_time_str']} | Q3: {stats['q3_time_str']}")
                ax.set_ylabel('人數', fontsize=FontSizes.AXIS_LABEL)
            else:
                gender_en = 'Male' if gender == '男' else 'Female'
                title = f"{gender_en} (n={stats['count']:,}, Std: {stats['std_time_str']}, CV: {stats['cv']:.1f}%)"
                subtitle = (f"Mean: {stats['mean_time_str']} ({stats['mean_pace']}/km) | "
                           f"Median: {stats['median_time_str']} ({stats['median_pace']}/km) | "
                           f"Q1: {stats['q1_time_str']} | Q3: {stats['q3_time_str']}")
                ax.set_ylabel('Count', fontsize=FontSizes.AXIS_LABEL)

            ax.set_title(f"{title}\n{subtitle}", fontsize=FontSizes.SUBTITLE, fontweight='bold')
            ax.grid(axis='y', alpha=0.3)
            ax.tick_params(axis='both', labelsize=FontSizes.TICK_LABEL)

        # X 軸標籤
        tick_indices, tick_labels = self.get_ticks(bins)
        axes[-1].set_xticks(tick_indices)
        axes[-1].set_xticklabels(tick_labels, fontsize=FontSizes.TICK_LABEL)

        if use_chinese:
            axes[-1].set_xlabel('完賽時間', fontsize=FontSizes.AXIS_LABEL)
            fig.suptitle(f'台北馬拉松 2025 - 性別分組完賽時間分布（{config.name}）',
                        fontsize=FontSizes.TITLE, fontweight='bold', y=1.02)
        else:
            axes[-1].set_xlabel('Finish Time', fontsize=FontSizes.AXIS_LABEL)
            fig.suptitle(f'Taipei Marathon 2025 - Gender Distribution ({config.name_en})',
                        fontsize=FontSizes.TITLE, fontweight='bold', y=1.02)

        legend_elements = self.create_legend(use_chinese)
        fig.legend(handles=legend_elements, loc='upper right', fontsize=FontSizes.LEGEND,
                  bbox_to_anchor=(0.99, 0.99))

        plt.tight_layout()
        return self.save_chart(fig, context)
