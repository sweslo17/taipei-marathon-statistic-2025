"""
完賽時間分裂式小提琴圖 (Split Violin Plot)
比較兩場賽事的完賽時間分布
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ...constants import RACE_COLORS
from ...core.multi_race_context import MultiRaceContext
from ...utils.time_utils import seconds_to_time_str
from .base_comparison import BaseComparisonProcessor


class SplitViolinProcessor(BaseComparisonProcessor):
    """
    完賽時間分裂式小提琴圖

    同一根 X 軸上，左半邊繪製台北馬，右半邊繪製渣打馬。
    內部疊加微型箱型圖標示中位數與四分位數。
    """

    name = "SplitViolin"
    description = "完賽時間分裂式小提琴圖"
    filename = "split_violin.png"

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """執行跨賽事小提琴圖分析"""
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料才能進行比較")
            return context

        context.ensure_output_dirs()

        # 設置圖表樣式
        self.setup_chart_style(context)

        # 確保所有賽事都有 chip_time_seconds 欄位
        for race in context.races.values():
            self.ensure_chip_time_seconds(race)

        chart_path = self._generate_split_violin(context)
        if chart_path:
            context.charts.append(chart_path)
            logger.info(f"已儲存: {chart_path}")

        return context

    def _generate_split_violin(self, context: MultiRaceContext) -> Path | None:
        """生成分裂式小提琴圖"""
        races = list(context.races.values())
        if len(races) < 2:
            logger.warning("需要至少 2 個賽事資料")
            return None

        # 取得兩個賽事的資料
        race1, race2 = races[0], races[1]

        # 轉換為小時
        times1 = race1.df['chip_time_seconds'].dropna() / 3600
        times2 = race2.df['chip_time_seconds'].dropna() / 3600

        # 過濾合理範圍 (2-6小時)
        times1 = times1[(times1 >= 2) & (times1 <= 6)]
        times2 = times2[(times2 >= 2) & (times2 <= 6)]

        # 計算統計值
        stats1 = {
            'median': np.median(times1),
            'q1': np.percentile(times1, 25),
            'q3': np.percentile(times1, 75),
            'mean': np.mean(times1),
        }
        stats2 = {
            'median': np.median(times2),
            'q1': np.percentile(times2, 25),
            'q3': np.percentile(times2, 75),
            'mean': np.mean(times2),
        }

        # 建立圖表
        fig, ax = plt.subplots(figsize=(12, 8))

        # 繪製分裂式小提琴圖
        positions = [1]

        # 左側小提琴（台北馬）- 只顯示左半邊
        vp1 = ax.violinplot(
            [times1.values],
            positions=positions,
            showmeans=False,
            showmedians=False,
            showextrema=False,
            widths=0.8,
        )

        # 右側小提琴（渣打馬）- 只顯示右半邊
        vp2 = ax.violinplot(
            [times2.values],
            positions=positions,
            showmeans=False,
            showmedians=False,
            showextrema=False,
            widths=0.8,
        )

        # 調整小提琴形狀 - 左側只保留左半邊
        for body in vp1['bodies']:
            m = np.mean(body.get_paths()[0].vertices[:, 0])
            body.get_paths()[0].vertices[:, 0] = np.clip(
                body.get_paths()[0].vertices[:, 0], -np.inf, m
            )
            body.set_facecolor(RACE_COLORS['taipei'])
            body.set_edgecolor('black')
            body.set_alpha(0.7)

        # 調整小提琴形狀 - 右側只保留右半邊
        for body in vp2['bodies']:
            m = np.mean(body.get_paths()[0].vertices[:, 0])
            body.get_paths()[0].vertices[:, 0] = np.clip(
                body.get_paths()[0].vertices[:, 0], m, np.inf
            )
            body.set_facecolor(RACE_COLORS['standard'])
            body.set_edgecolor('black')
            body.set_alpha(0.7)

        # 添加微型箱型圖
        box_width = 0.08

        # 台北馬的箱型圖（左側）
        ax.vlines(positions[0] - 0.15, stats1['q1'], stats1['q3'],
                  color='black', linewidth=2)
        ax.scatter([positions[0] - 0.15], [stats1['median']],
                   color='white', s=100, zorder=10, edgecolor='black', linewidth=2)
        ax.hlines([stats1['q1'], stats1['q3']],
                  positions[0] - 0.15 - box_width, positions[0] - 0.15 + box_width,
                  color='black', linewidth=2)

        # 渣打馬的箱型圖（右側）
        ax.vlines(positions[0] + 0.15, stats2['q1'], stats2['q3'],
                  color='black', linewidth=2)
        ax.scatter([positions[0] + 0.15], [stats2['median']],
                   color='white', s=100, zorder=10, edgecolor='black', linewidth=2)
        ax.hlines([stats2['q1'], stats2['q3']],
                  positions[0] + 0.15 - box_width, positions[0] + 0.15 + box_width,
                  color='black', linewidth=2)

        # 設定 Y 軸刻度（時間格式）
        y_ticks = np.arange(2, 6.5, 0.5)
        y_labels = [f"{int(h)}:{int((h % 1) * 60):02d}" for h in y_ticks]
        ax.set_yticks(y_ticks)
        ax.set_yticklabels(y_labels, fontsize=12)

        # 設定 X 軸
        ax.set_xticks([1])
        ax.set_xticklabels(['完賽時間分布'], fontsize=14)
        ax.set_xlim(0.3, 1.7)

        # 添加圖例
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor=RACE_COLORS['taipei'], alpha=0.7,
                  edgecolor='black', label=race1.race_config.name),
            Patch(facecolor=RACE_COLORS['standard'], alpha=0.7,
                  edgecolor='black', label=race2.race_config.name),
        ]
        ax.legend(handles=legend_elements, loc='upper right', fontsize=12)

        # 添加統計標註（使用 HH:MM 格式）
        annotation_text = (
            f"{race1.race_config.name}:\n"
            f"  中位數: {self._hours_to_hhmm(stats1['median'])}\n"
            f"  Q1-Q3: {self._hours_to_hhmm(stats1['q1'])} - {self._hours_to_hhmm(stats1['q3'])}\n"
            f"  人數: {len(times1):,}\n\n"
            f"{race2.race_config.name}:\n"
            f"  中位數: {self._hours_to_hhmm(stats2['median'])}\n"
            f"  Q1-Q3: {self._hours_to_hhmm(stats2['q1'])} - {self._hours_to_hhmm(stats2['q3'])}\n"
            f"  人數: {len(times2):,}"
        )
        ax.text(0.02, 0.98, annotation_text, transform=ax.transAxes,
                fontsize=10, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        # 標題和標籤
        ax.set_title('完賽時間分布比較 (Split Violin Plot)', fontsize=16, fontweight='bold')
        ax.set_ylabel('完賽時間 (Hours:Minutes)', fontsize=12)

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        # 儲存統計結果
        context.set_comparison_result('split_violin_stats', {
            race1.source_id: stats1,
            race2.source_id: stats2,
        })

        return output_path

    def _hours_to_hhmm(self, hours: float) -> str:
        """將小時轉換為 H:MM 格式"""
        total_minutes = int(hours * 60)
        h = total_minutes // 60
        m = total_minutes % 60
        return f"{h}:{m:02d}"

    def _hours_to_hms(self, hours: float) -> str:
        """將小時轉換為 H:MM:SS 格式"""
        total_seconds = int(hours * 3600)
        h = total_seconds // 3600
        m = (total_seconds % 3600) // 60
        s = total_seconds % 60
        return f"{h}:{m:02d}:{s:02d}"
