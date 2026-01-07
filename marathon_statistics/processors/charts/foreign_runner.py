"""
外國跑者分析處理器
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ...core.context import AnalysisContext
from ...constants import COUNTRY_NAMES, TAIWAN_CODES
from ...utils.statistics_utils import calculate_statistics
from ...utils.chart_utils import get_histogram_data, FontSizes
from ...utils.time_utils import seconds_to_time_str, minutes_to_hmm
from .base_chart import BaseChartProcessor


class TaiwanVsForeignProcessor(BaseChartProcessor):
    """台灣 vs 外國跑者比較處理器"""

    name = "TaiwanVsForeign"
    description = "繪製台灣 vs 外國跑者成績比較圖"
    filename = "taiwan_vs_foreign.png"

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        df = context.df
        config = context.race_config
        use_chinese = context.use_chinese

        # 分離台灣和外國跑者
        tw_df = df[df['country'].isin(TAIWAN_CODES)]
        foreign_df = df[~df['country'].isin(TAIWAN_CODES)]

        tw_stats = calculate_statistics(tw_df, "台灣" if use_chinese else "Taiwan", config.distance_km)
        foreign_stats = calculate_statistics(foreign_df, "外國" if use_chinese else "Foreign", config.distance_km)

        context.set_statistic('taiwan_vs_foreign', {
            'taiwan': tw_stats.to_dict(),
            'foreign': foreign_stats.to_dict(),
        })

        # 繪製圖表
        bins = self.get_bins(context)

        tw_times = tw_df['chip_time_seconds'] / 60
        foreign_times = foreign_df['chip_time_seconds'] / 60
        tw_counts = get_histogram_data(tw_times, bins)
        foreign_counts = get_histogram_data(foreign_times, bins)

        fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

        groups = [
            ('台灣', tw_stats, tw_counts, '#4CAF50'),
            ('外國', foreign_stats, foreign_counts, '#FF9800')
        ]

        x = np.arange(len(bins) - 1)

        for i, (name, stats, counts, color) in enumerate(groups):
            ax = axes[i]
            ax.bar(x, counts, color=color, alpha=0.8, edgecolor='black', linewidth=0.5)

            self.add_stat_lines(ax, stats.to_dict(), bins, use_chinese)

            if use_chinese:
                label = '台灣跑者' if name == '台灣' else '外國跑者'
                title = f"{label} (n={stats.count:,}, 標準差: {stats.std_time_str}, CV: {stats.cv:.1f}%)"
                subtitle = (f"平均: {stats.mean_time_str} ({stats.mean_pace}/km) | "
                           f"中位數: {stats.median_time_str} | Q1: {stats.q1_time_str} | Q3: {stats.q3_time_str}")
                ax.set_ylabel('人數', fontsize=FontSizes.AXIS_LABEL)
            else:
                label = 'Taiwan Runners' if name == '台灣' else 'Foreign Runners'
                title = f"{label} (n={stats.count:,}, Std: {stats.std_time_str}, CV: {stats.cv:.1f}%)"
                subtitle = (f"Mean: {stats.mean_time_str} ({stats.mean_pace}/km) | "
                           f"Median: {stats.median_time_str} | Q1: {stats.q1_time_str} | Q3: {stats.q3_time_str}")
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
            fig.suptitle(f'台北馬拉松 2025 - 台灣 vs 外國跑者成績比較（{config.name}）',
                        fontsize=FontSizes.TITLE, fontweight='bold', y=1.02)
        else:
            axes[-1].set_xlabel('Finish Time', fontsize=FontSizes.AXIS_LABEL)
            fig.suptitle(f'Taipei Marathon 2025 - Taiwan vs Foreign Runner Comparison ({config.name_en})',
                        fontsize=FontSizes.TITLE, fontweight='bold', y=1.02)

        legend_elements = self.create_legend(use_chinese)
        fig.legend(handles=legend_elements, loc='upper right', fontsize=FontSizes.LEGEND,
                  bbox_to_anchor=(0.99, 0.99))

        plt.tight_layout()

        # 輸出比較報告
        self._print_comparison(tw_stats, foreign_stats, use_chinese)

        return self.save_chart(fig, context)

    def _print_comparison(self, tw_stats, foreign_stats, use_chinese: bool) -> None:
        """輸出比較報告"""
        print("\n" + "="*70)
        print("【台灣 vs 外國跑者成績比較】" if use_chinese else "[Taiwan vs Foreign Runner Comparison]")
        print("="*70)

        mean_diff = tw_stats.mean_seconds - foreign_stats.mean_seconds
        median_diff = tw_stats.median_seconds - foreign_stats.median_seconds

        print(f"\n{'指標':<20} {'台灣跑者':>15} {'外國跑者':>15} {'差異':>15}")
        print("-" * 65)
        print(f"{'人數':<20} {tw_stats.count:>15,} {foreign_stats.count:>15,}")
        print(f"{'平均完賽時間':<18} {tw_stats.mean_time_str:>15} {foreign_stats.mean_time_str:>15} {seconds_to_time_str(abs(mean_diff)):>15}")
        print(f"{'中位數完賽時間':<17} {tw_stats.median_time_str:>15} {foreign_stats.median_time_str:>15} {seconds_to_time_str(abs(median_diff)):>15}")
        print(f"{'Q1 (前25%)':<20} {tw_stats.q1_time_str:>15} {foreign_stats.q1_time_str:>15}")
        print(f"{'Q3 (後25%)':<20} {tw_stats.q3_time_str:>15} {foreign_stats.q3_time_str:>15}")
        print(f"{'標準差':<20} {tw_stats.std_time_str:>15} {foreign_stats.std_time_str:>15}")
        print(f"{'變異係數 (CV)':<20} {tw_stats.cv:>14.1f}% {foreign_stats.cv:>14.1f}%")

        faster = "外國跑者" if mean_diff > 0 else "台灣跑者"
        print(f"\n結論: {faster}平均完賽時間較快，差距約 {seconds_to_time_str(abs(mean_diff))}")


class CountryRankingProcessor(BaseChartProcessor):
    """各國平均成績排名處理器"""

    name = "CountryRanking"
    description = "繪製各國平均成績排名圖"
    filename = "country_performance_ranking.png"

    def __init__(self, min_runners: int = 5):
        self.min_runners = min_runners

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        df = context.df
        config = context.race_config
        use_chinese = context.use_chinese

        # 排除台灣跑者
        foreign_df = df[~df['country'].isin(TAIWAN_CODES)]

        # 計算各國統計
        country_stats = []
        for country in foreign_df['country'].unique():
            country_df = foreign_df[foreign_df['country'] == country]
            if len(country_df) >= self.min_runners:
                stats = calculate_statistics(country_df, country, config.distance_km)
                country_name = COUNTRY_NAMES.get(country, country)
                country_stats.append({
                    'code': country,
                    'name': country_name,
                    **stats.to_dict(),
                })

        country_stats.sort(key=lambda x: x['mean_seconds'])
        context.set_statistic('country_ranking', country_stats)

        # 繪製圖表
        fig, ax = plt.subplots(figsize=(12, max(8, len(country_stats) * 0.4)))

        countries = [f"{c['name']} ({c['count']}人)" for c in country_stats]
        mean_times = [c['mean_seconds'] / 60 for c in country_stats]
        colors = plt.cm.RdYlGn_r(np.linspace(0.2, 0.8, len(country_stats)))

        y_pos = np.arange(len(countries))

        bars = ax.barh(y_pos, mean_times, color=colors, edgecolor='black', linewidth=0.5, alpha=0.8)

        for i, (bar, stats) in enumerate(zip(bars, country_stats)):
            width = bar.get_width()
            ax.annotate(f"{stats['mean_time_str']}",
                       xy=(width, bar.get_y() + bar.get_height()/2),
                       xytext=(3, 0), textcoords="offset points",
                       ha='left', va='center', fontsize=FontSizes.ANNOTATION, fontweight='bold')

        ax.set_yticks(y_pos)
        ax.set_yticklabels(countries, fontsize=FontSizes.TICK_LABEL)
        ax.invert_yaxis()

        ax.set_xlim(config.time_min_minutes, config.time_max_minutes)
        tick_positions = np.arange(config.time_min_minutes, config.time_max_minutes + 1, 30)
        tick_labels = [minutes_to_hmm(t) for t in tick_positions]
        ax.set_xticks(tick_positions)
        ax.set_xticklabels(tick_labels, fontsize=FontSizes.TICK_LABEL)

        if use_chinese:
            ax.set_xlabel('平均完賽時間', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('國家 (跑者人數)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(f'台北馬拉松 2025 - 外國跑者各國平均成績排名（{config.name}）\n'
                        f'(最少 {self.min_runners} 人參賽的國家)',
                        fontsize=FontSizes.TITLE, fontweight='bold')
        else:
            ax.set_xlabel('Average Finish Time', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('Country (Runner Count)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(f'Taipei Marathon 2025 - Foreign Runner Performance by Country ({config.name_en})\n'
                        f'(Countries with at least {self.min_runners} runners)',
                        fontsize=FontSizes.TITLE, fontweight='bold')

        ax.grid(axis='x', alpha=0.3)

        plt.tight_layout()

        # 輸出報告
        self._print_ranking(country_stats, use_chinese)

        return self.save_chart(fig, context)

    def _print_ranking(self, country_stats: list, use_chinese: bool) -> None:
        """輸出排名報告"""
        print("\n" + "="*70)
        print("【外國跑者各國平均成績排名】" if use_chinese else "[Foreign Runner Performance by Country]")
        print("="*70)
        print(f"(統計門檻: 至少 {self.min_runners} 人參賽)")

        print(f"\n{'排名':<5} {'國家':<12} {'人數':>8} {'平均時間':>12} {'中位數':>12} {'CV':>8}")
        print("-" * 60)

        for i, stats in enumerate(country_stats, 1):
            print(f"{i:<5} {stats['name']:<12} {stats['count']:>8,} "
                  f"{stats['mean_time_str']:>12} {stats['median_time_str']:>12} {stats['cv']:>7.1f}%")

        print(f"\n共 {len(country_stats)} 個國家達到統計門檻")

        if country_stats:
            fastest = country_stats[0]
            slowest = country_stats[-1]
            print(f"\n最快: {fastest['name']} (平均 {fastest['mean_time_str']})")
            print(f"最慢: {slowest['name']} (平均 {slowest['mean_time_str']})")

            by_cv = sorted(country_stats, key=lambda x: x['cv'])
            print(f"\n成績最一致: {by_cv[0]['name']} (CV: {by_cv[0]['cv']:.1f}%)")
            print(f"成績最分散: {by_cv[-1]['name']} (CV: {by_cv[-1]['cv']:.1f}%)")
