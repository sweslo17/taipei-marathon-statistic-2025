"""
年齡分組圖表處理器
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ...core.context import AnalysisContext
from ...constants import AGE_GROUP_ORDER
from ...utils.statistics_utils import calculate_statistics
from ...utils.chart_utils import get_histogram_data, FontSizes
from .base_chart import BaseChartProcessor


class AgeGroupProcessor(BaseChartProcessor):
    """年齡分組比較處理器（分性別）"""

    name = "AgeGroup"
    description = "繪製年齡分組比較圖（分性別）"

    def __init__(self):
        self._current_gender = None

    @property
    def filename(self) -> str:
        return f"age_group_{self._current_gender}.png"

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        # 分別為男性和女性生成圖表
        male_path = self._generate_for_gender(context, '男')
        female_path = self._generate_for_gender(context, '女')
        return male_path  # 返回最後一個路徑

    def process(self, context: AnalysisContext) -> AnalysisContext:
        # 覆寫 process 以處理兩個性別
        male_path = self._generate_for_gender(context, '男')
        if male_path:
            context.charts.append(male_path)
            print(f"已儲存: {male_path}")

        female_path = self._generate_for_gender(context, '女')
        if female_path:
            context.charts.append(female_path)
            print(f"已儲存: {female_path}")

        return context

    def _generate_for_gender(self, context: AnalysisContext, gender: str) -> Path | None:
        self._current_gender = gender
        df = context.df
        config = context.race_config
        use_chinese = context.use_chinese

        df_gender = df[df['gender'] == gender]

        existing_groups = [g for g in AGE_GROUP_ORDER if g in df_gender['age_group'].values]

        if not existing_groups:
            print(f"警告: {gender} 沒有符合的年齡組資料")
            return None

        age_stats = {}
        for group in existing_groups:
            group_df = df_gender[df_gender['age_group'] == group]
            if len(group_df) > 0:
                stats = calculate_statistics(group_df, group, config.distance_km)
                age_stats[group] = stats.to_dict()

        context.set_statistic(f'age_groups_{gender}', age_stats)

        # 繪製圖表
        bins = self.get_bins(context)

        group_counts = {}
        for group in existing_groups:
            times = df_gender[df_gender['age_group'] == group]['chip_time_seconds'] / 60
            group_counts[group] = get_histogram_data(times, bins)

        n_groups = len(existing_groups)
        fig, axes = plt.subplots(n_groups, 1, figsize=(14, 2.5 * n_groups), sharex=True)

        if n_groups == 1:
            axes = [axes]

        colors = plt.cm.tab10(np.linspace(0, 1, len(existing_groups)))
        x = np.arange(len(bins) - 1)

        for i, group in enumerate(existing_groups):
            ax = axes[i]
            stats = age_stats[group]
            ax.bar(x, group_counts[group], color=colors[i], alpha=0.8,
                   edgecolor='black', linewidth=0.5)

            self.add_stat_lines(ax, stats, bins, use_chinese)

            if use_chinese:
                title = f"{group} (n={stats['count']:,}, 標準差: {stats['std_time_str']}, CV: {stats['cv']:.1f}%)"
                subtitle = (f"平均: {stats['mean_time_str']} | 中位數: {stats['median_time_str']} | "
                           f"Q1: {stats['q1_time_str']} | Q3: {stats['q3_time_str']}")
                ax.set_ylabel('人數', fontsize=FontSizes.AXIS_LABEL)
            else:
                title = f"{group} (n={stats['count']:,}, Std: {stats['std_time_str']}, CV: {stats['cv']:.1f}%)"
                subtitle = (f"Mean: {stats['mean_time_str']} | Median: {stats['median_time_str']} | "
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
            gender_label = '男性' if gender == '男' else '女性'
            fig.suptitle(f'台北馬拉松 2025 - {gender_label}年齡分組完賽時間分布（{config.name}）',
                        fontsize=FontSizes.TITLE, fontweight='bold', y=1.01)
        else:
            axes[-1].set_xlabel('Finish Time', fontsize=FontSizes.AXIS_LABEL)
            gender_en = 'Male' if gender == '男' else 'Female'
            fig.suptitle(f'Taipei Marathon 2025 - {gender_en} Age Group Distribution ({config.name_en})',
                        fontsize=FontSizes.TITLE, fontweight='bold', y=1.01)

        legend_elements = self.create_legend(use_chinese)
        fig.legend(handles=legend_elements, loc='upper right', fontsize=FontSizes.LEGEND,
                  bbox_to_anchor=(0.99, 0.99))

        plt.tight_layout()
        return self.save_chart(fig, context)
