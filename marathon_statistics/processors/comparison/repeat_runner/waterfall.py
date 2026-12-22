"""
重複參賽者瀑布圖 (Waterfall Chart)
Waterfall chart showing individual performance changes
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from .base_repeat import BaseRepeatRunnerProcessor


class RepeatRunnerWaterfallProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者瀑布圖

    - X軸: 跑者 (依進步幅度排序)
    - Y軸: 時間變化 (分鐘)
    - 顏色: 綠=進步, 紅=退步
    """

    name = "RepeatRunnerWaterfall"
    description = "重複參賽者瀑布圖"
    filename = "repeat_runner_waterfall.png"

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成瀑布圖"""
        if not matched_runners:
            logger.warning("無配對跑者資料")
            return None

        # 過濾有效資料
        valid_runners = self._filter_valid_runners(matched_runners)
        if not valid_runners:
            logger.warning("無有效配對跑者資料")
            return None

        # 計算時間差並排序（依進步幅度，負值=進步）
        runners_sorted = sorted(
            valid_runners,
            key=lambda r: r.time_diff_seconds,
        )

        # 準備資料（顯示所有跑者）
        time_diffs_min = [r.time_diff_seconds / 60 for r in runners_sorted]
        total_count = len(runners_sorted)
        colors = [
            self.IMPROVED_COLOR if diff < -2 else
            self.DECLINED_COLOR if diff > 2 else
            self.UNCHANGED_COLOR
            for diff in time_diffs_min
        ]

        # 建立圖表（寬度根據人數調整，但有上限）
        fig_width = min(20, max(12, total_count * 0.025))
        fig, ax = plt.subplots(figsize=(fig_width, 8))

        # 繪製柱狀圖
        x_pos = np.arange(total_count)
        bars = ax.bar(
            x_pos,
            time_diffs_min,
            color=colors,
            width=1.0,  # 連續無間隙
            edgecolor='none',  # 無邊框更乾淨
        )

        # Y = 0 參考線
        ax.axhline(y=0, color='black', linewidth=1, alpha=0.7)

        # 設定 Y 軸
        y_max = max(abs(min(time_diffs_min)), abs(max(time_diffs_min)))
        y_limit = min(y_max * 1.1, 60)  # 最多顯示 60 分鐘
        ax.set_ylim(-y_limit, y_limit)
        ax.set_ylabel('時間變化 (分鐘)\n負值=進步, 正值=退步', fontsize=12)

        # 設定 X 軸
        ax.set_xlim(-0.5, total_count - 0.5)
        ax.set_xlabel(f'跑者 (依進步幅度排序, n={total_count})', fontsize=12)

        # 隱藏 X 軸刻度
        ax.set_xticks([])

        # 標題
        ax.set_title(
            '重複參賽者完賽時間變化瀑布圖',
            fontsize=16,
            fontweight='bold',
        )

        # 圖例
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor=self.IMPROVED_COLOR, edgecolor='white', label='進步 (>2分鐘)'),
            Patch(facecolor=self.UNCHANGED_COLOR, edgecolor='white', label='持平 (±2分鐘)'),
            Patch(facecolor=self.DECLINED_COLOR, edgecolor='white', label='退步 (>2分鐘)'),
        ]
        ax.legend(handles=legend_elements, loc='upper left', fontsize=10)

        # 統計摘要
        improved_count = sum(1 for d in time_diffs_min if d < -2)
        declined_count = sum(1 for d in time_diffs_min if d > 2)
        unchanged_count = sum(1 for d in time_diffs_min if -2 <= d <= 2)

        # 最大進步/退步
        max_improved = min(time_diffs_min)
        max_declined = max(time_diffs_min)

        stats_text = (
            f'總人數: {total_count}\n'
            f'進步: {improved_count} ({improved_count/len(time_diffs_min)*100:.1f}%)\n'
            f'持平: {unchanged_count} ({unchanged_count/len(time_diffs_min)*100:.1f}%)\n'
            f'退步: {declined_count} ({declined_count/len(time_diffs_min)*100:.1f}%)\n'
            f'最大進步: {abs(max_improved):.1f} 分鐘\n'
            f'最大退步: {max_declined:.1f} 分鐘'
        )

        ax.text(
            0.98, 0.98, stats_text,
            transform=ax.transAxes,
            fontsize=10,
            verticalalignment='top',
            horizontalalignment='right',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9),
        )

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return output_path
