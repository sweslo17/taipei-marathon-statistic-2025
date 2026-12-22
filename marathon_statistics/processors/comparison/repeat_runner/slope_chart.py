"""
重複參賽者時間變化分布圖 (Time Difference Histogram)
Histogram showing distribution of finish time changes between two races
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from .base_repeat import BaseRepeatRunnerProcessor


class RepeatRunnerSlopeProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者時間變化分布圖

    以直方圖顯示完賽時間變化的分布：
    - X軸: 時間變化 (分鐘)，負值=進步，正值=退步
    - Y軸: 人數
    - 顏色區分進步/退步/持平
    """

    name = "RepeatRunnerSlope"
    description = "重複參賽者時間變化分布圖"
    filename = "repeat_runner_slope.png"

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成時間變化分布圖"""
        if not matched_runners:
            logger.warning("無配對跑者資料")
            return None

        # 過濾有效資料
        valid_runners = self._filter_valid_runners(matched_runners)
        if not valid_runners:
            logger.warning("無有效配對跑者資料")
            return None

        taipei_name, scm_name = self._get_race_names(context)

        # 計算時間差（分鐘）
        time_diffs = np.array([r.time_diff_seconds / 60 for r in valid_runners])

        # 建立圖表
        fig, ax = plt.subplots(figsize=(12, 7))

        # 設定 bin 邊界（每 5 分鐘一格）
        bin_width = 5
        x_min = min(-60, np.floor(time_diffs.min() / bin_width) * bin_width)
        x_max = max(60, np.ceil(time_diffs.max() / bin_width) * bin_width)
        bins = np.arange(x_min, x_max + bin_width, bin_width)

        # 分離進步、退步、持平的資料
        improved = time_diffs[time_diffs < -2]
        declined = time_diffs[time_diffs > 2]
        unchanged = time_diffs[(time_diffs >= -2) & (time_diffs <= 2)]

        # 繪製堆疊直方圖
        ax.hist(
            [improved, unchanged, declined],
            bins=bins,
            stacked=True,
            color=[self.IMPROVED_COLOR, self.UNCHANGED_COLOR, self.DECLINED_COLOR],
            edgecolor='white',
            linewidth=0.5,
            label=[
                f'進步 (n={len(improved)}, {len(improved)/len(valid_runners)*100:.1f}%)',
                f'持平 (n={len(unchanged)}, {len(unchanged)/len(valid_runners)*100:.1f}%)',
                f'退步 (n={len(declined)}, {len(declined)/len(valid_runners)*100:.1f}%)',
            ],
        )

        # 繪製 X=0 參考線
        ax.axvline(x=0, color='black', linestyle='-', linewidth=1.5, alpha=0.7)

        # 繪製 ±2 分鐘參考線（持平區域邊界）
        ax.axvline(x=-2, color='gray', linestyle='--', linewidth=1, alpha=0.5)
        ax.axvline(x=2, color='gray', linestyle='--', linewidth=1, alpha=0.5)

        # 設定軸標籤
        ax.set_xlabel(f'完賽時間變化 ({scm_name} - {taipei_name}) (分鐘)', fontsize=12)
        ax.set_ylabel('人數', fontsize=12)

        # 設定 X 軸範圍和刻度
        ax.set_xlim(x_min, x_max)
        ax.set_xticks(np.arange(x_min, x_max + 10, 10))

        # 添加區域標籤
        y_max = ax.get_ylim()[1]
        ax.text(x_min + 5, y_max * 0.95, '← 進步', fontsize=12,
                color=self.IMPROVED_COLOR, fontweight='bold', va='top')
        ax.text(x_max - 5, y_max * 0.95, '退步 →', fontsize=12,
                color=self.DECLINED_COLOR, fontweight='bold', va='top', ha='right')

        # 標題
        ax.set_title(
            '重複參賽者完賽時間變化分布',
            fontsize=16,
            fontweight='bold',
        )

        # 圖例
        ax.legend(loc='upper right', fontsize=10)

        # 添加統計摘要
        mean_diff = np.mean(time_diffs)
        median_diff = np.median(time_diffs)
        std_diff = np.std(time_diffs)

        # 計算進步/退步的平均幅度
        mean_improved = np.mean(improved) if len(improved) > 0 else 0
        mean_declined = np.mean(declined) if len(declined) > 0 else 0

        stats_text = (
            f'總人數: {len(valid_runners)}\n'
            f'平均變化: {mean_diff:+.1f} 分鐘\n'
            f'中位數: {median_diff:+.1f} 分鐘\n'
            f'標準差: {std_diff:.1f} 分鐘\n'
            f'─────────────\n'
            f'進步者平均: {mean_improved:.1f} 分鐘\n'
            f'退步者平均: +{mean_declined:.1f} 分鐘'
        )

        ax.text(
            0.02, 0.98, stats_text,
            transform=ax.transAxes,
            fontsize=10,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9),
        )

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return output_path
