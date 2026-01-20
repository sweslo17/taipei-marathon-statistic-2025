"""
門檻達標率堆疊圖 (Threshold Achievement Stacked Bar)
比較兩場賽事各時間門檻的達標分布
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ...constants import THRESHOLD_COLORS
from ...core.multi_race_context import MultiRaceContext
from .base_comparison import BaseComparisonProcessor


class ThresholdAchievementProcessor(BaseComparisonProcessor):
    """
    門檻達標率堆疊圖

    100% 堆疊長條圖，依完賽時間區間分類：
    - Sub 3 ( < 3:00:00 )
    - Sub 3:30 ( 3:00:01 ~ 3:30:00 )
    - Sub 4 ( 3:30:01 ~ 4:00:00 )
    - Sub 5 ( 4:00:01 ~ 5:00:00 )
    - Over 5 ( > 5:00:00 )
    """

    name = "ThresholdAchievement"
    description = "門檻達標率堆疊圖"
    filename = "threshold_achievement.png"

    # 時間門檻定義（秒）
    THRESHOLDS = [
        ('sub3', 'Sub 3', 0, 3 * 3600),
        ('sub330', 'Sub 3:30', 3 * 3600, 3.5 * 3600),
        ('sub4', 'Sub 4', 3.5 * 3600, 4 * 3600),
        ('sub5', 'Sub 5', 4 * 3600, 5 * 3600),
        ('over5', 'Over 5', 5 * 3600, float('inf')),
    ]

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """執行門檻達標分析"""
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料才能進行比較")
            return context

        context.ensure_output_dirs()

        # 設置圖表樣式
        self.setup_chart_style(context)

        # 確保所有賽事都有 chip_time_seconds 欄位
        for race in context.races.values():
            self.ensure_chip_time_seconds(race)

        chart_path = self._generate_threshold_stacked(context)
        if chart_path:
            context.charts.append(chart_path)
            logger.info(f"已儲存: {chart_path}")

        return context

    def _categorize_threshold(self, seconds: float) -> str | None:
        """將完賽時間分類至門檻"""
        if seconds is None or np.isnan(seconds):
            return None

        for key, _, min_time, max_time in self.THRESHOLDS:
            if min_time <= seconds < max_time:
                return key
        return None

    def _generate_threshold_stacked(self, context: MultiRaceContext) -> Path | None:
        """生成門檻達標率堆疊圖"""
        races = list(context.races.values())
        if len(races) < 2:
            logger.warning("需要至少 2 個賽事資料")
            return None

        race_stats = {}

        for race in races:
            df = race.df.copy()

            # 分類每位跑者
            df['threshold_category'] = df['chip_time_seconds'].apply(self._categorize_threshold)

            # 過濾有效資料
            valid_df = df[df['threshold_category'].notna()]
            total = len(valid_df)

            if total == 0:
                logger.warning(f"{race.race_config.name} 沒有有效的完賽資料")
                continue

            # 計算各類別統計
            category_counts = valid_df['threshold_category'].value_counts()

            stats = {}
            for key, label, _, _ in self.THRESHOLDS:
                count = category_counts.get(key, 0)
                pct = count / total * 100
                stats[key] = {'count': count, 'pct': pct, 'label': label}

            stats['total'] = total
            race_stats[race.source_id] = {
                'name': race.race_config.name,
                'stats': stats,
            }

        if len(race_stats) < 2:
            logger.warning("有效資料不足以進行比較")
            return None

        # 建立圖表
        fig, ax = plt.subplots(figsize=(12, 8))

        race_ids = list(race_stats.keys())
        x = np.arange(len(race_ids))
        width = 0.5

        # 繪製堆疊長條圖（由下往上：快到慢）
        bottom = np.zeros(len(race_ids))

        for key, label, _, _ in self.THRESHOLDS:
            values = [race_stats[rid]['stats'].get(key, {'pct': 0})['pct'] for rid in race_ids]
            bars = ax.bar(x, values, width, label=label,
                         bottom=bottom, color=THRESHOLD_COLORS[key],
                         edgecolor='black', alpha=0.85)

            # 添加百分比標籤
            for i, (bar, v) in enumerate(zip(bars, values)):
                if v >= 3:  # 只顯示佔比 >= 3% 的標籤
                    # 根據背景色選擇文字顏色
                    text_color = 'white' if key in ['sub3', 'sub330'] else 'black'
                    ax.text(bar.get_x() + bar.get_width() / 2,
                           bottom[i] + v / 2,
                           f'{v:.1f}%',
                           ha='center', va='center',
                           fontsize=11, fontweight='bold',
                           color=text_color)

            bottom += values

        # 設定 X 軸
        race_labels = [race_stats[rid]['name'] for rid in race_ids]
        ax.set_xticks(x)
        ax.set_xticklabels(race_labels, fontsize=12)

        # 設定 Y 軸
        ax.set_ylabel('百分比 (%)', fontsize=12)
        ax.set_ylim(0, 100)

        # 圖例
        ax.legend(loc='upper right', fontsize=11)

        # 標題
        ax.set_title('完賽時間門檻達標率比較', fontsize=14, fontweight='bold')

        # 添加各賽事人數說明
        info_text = '\n'.join([
            f"{race_stats[rid]['name']}: {race_stats[rid]['stats']['total']:,} 人"
            for rid in race_ids
        ])
        ax.text(0.02, 0.98, info_text, transform=ax.transAxes,
               fontsize=10, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        plt.tight_layout()

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        # 儲存統計結果
        context.set_comparison_result('threshold_achievement_stats', race_stats)

        return output_path
