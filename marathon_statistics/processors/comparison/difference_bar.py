"""
差異百分比長條圖 (Difference Bar Chart)
比較兩場賽事在各時間區間的人數佔比差異
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from loguru import logger

from ...constants import RACE_COLORS
from ...core.multi_race_context import MultiRaceContext
from .base_comparison import BaseComparisonProcessor


class DifferenceBarProcessor(BaseComparisonProcessor):
    """
    差異百分比長條圖

    將完賽時間每 15 分鐘分一組，計算各組在該賽事中的佔比，
    顯示 (渣打佔比%) - (台北佔比%) 的差異值。
    正值與負值使用不同顏色區分。
    """

    name = "DifferenceBar"
    description = "完賽時間差異百分比長條圖"
    filename = "difference_bar.png"

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """執行差異百分比分析"""
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料才能進行比較")
            return context

        context.ensure_output_dirs()

        # 設置圖表樣式
        self.setup_chart_style(context)

        # 確保所有賽事都有 chip_time_seconds 欄位
        for race in context.races.values():
            self.ensure_chip_time_seconds(race)

        chart_path = self._generate_difference_bar(context)
        if chart_path:
            context.charts.append(chart_path)
            logger.info(f"已儲存: {chart_path}")

        return context

    def _generate_difference_bar(self, context: MultiRaceContext) -> Path | None:
        """生成差異百分比長條圖"""
        races = list(context.races.values())
        if len(races) < 2:
            logger.warning("需要至少 2 個賽事資料")
            return None

        # 取得兩個賽事的資料（假設第一個是台北馬，第二個是渣打馬）
        race1, race2 = races[0], races[1]

        # 轉換為分鐘
        times1 = race1.df['chip_time_seconds'].dropna() / 60
        times2 = race2.df['chip_time_seconds'].dropna() / 60

        # 定義時間區間 (每 15 分鐘一組)
        bins = list(range(120, 360, 15))  # 2:00 到 6:00，每 15 分鐘
        bins = [0] + bins + [600]  # 加上首尾

        # 定義標籤
        labels = ['<2:00']
        for i in range(len(bins) - 3):
            start_h = bins[i + 1] // 60
            start_m = bins[i + 1] % 60
            end_h = bins[i + 2] // 60
            end_m = bins[i + 2] % 60
            labels.append(f"{start_h}:{start_m:02d}-{end_h}:{end_m:02d}")
        labels.append('>5:30')

        # 計算各區間的人數
        counts1, _ = np.histogram(times1, bins=bins)
        counts2, _ = np.histogram(times2, bins=bins)

        # 轉換為百分比
        pct1 = counts1 / len(times1) * 100
        pct2 = counts2 / len(times2) * 100

        # 計算差異 (渣打 - 台北)
        diff = pct2 - pct1

        # 建立圖表
        fig, ax = plt.subplots(figsize=(16, 8))

        x = np.arange(len(labels))
        width = 0.7

        # 根據正負值設定顏色
        colors = [RACE_COLORS['standard'] if d >= 0 else RACE_COLORS['taipei'] for d in diff]

        bars = ax.bar(x, diff, width, color=colors, edgecolor='black', alpha=0.8)

        # 添加數值標籤
        for bar, d in zip(bars, diff):
            height = bar.get_height()
            va = 'bottom' if height >= 0 else 'top'
            offset = 0.3 if height >= 0 else -0.3
            if abs(d) >= 0.5:  # 只標註差異較大的區間
                ax.text(bar.get_x() + bar.get_width() / 2, height + offset,
                        f'{d:+.1f}%', ha='center', va=va, fontsize=9, fontweight='bold')

        # 添加零線
        ax.axhline(y=0, color='black', linestyle='-', linewidth=1)

        # 設定 X 軸
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=10)
        ax.set_xlabel('完賽時間區間', fontsize=12)

        # 設定 Y 軸
        ax.set_ylabel('百分點差異 (渣打% - 台北%)', fontsize=12)
        y_max = max(abs(diff.min()), abs(diff.max())) * 1.2
        ax.set_ylim(-y_max, y_max)

        # 添加圖例（移至左上角避免與數值標籤重疊）
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor=RACE_COLORS['standard'], alpha=0.8,
                  edgecolor='black', label=f'正值: {race2.race_config.name} 佔比較高'),
            Patch(facecolor=RACE_COLORS['taipei'], alpha=0.8,
                  edgecolor='black', label=f'負值: {race1.race_config.name} 佔比較高'),
        ]
        ax.legend(handles=legend_elements, loc='upper left', fontsize=10)

        # 標題
        ax.set_title(
            f'完賽時間分布差異比較\n{race2.race_config.name} vs {race1.race_config.name}',
            fontsize=14, fontweight='bold'
        )

        plt.tight_layout()

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        # 儲存統計結果
        context.set_comparison_result('difference_bar_data', {
            'labels': labels,
            'diff': diff.tolist(),
            race1.source_id: {'counts': counts1.tolist(), 'pct': pct1.tolist()},
            race2.source_id: {'counts': counts2.tolist(), 'pct': pct2.tolist()},
        })

        return output_path
