"""
重複參賽者一致性散佈圖 (Consistency Scatter)
Scatter plot comparing finish times between two races
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from .base_repeat import BaseRepeatRunnerProcessor


class RepeatRunnerConsistencyProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者一致性散佈圖

    - X軸: 台北馬完賽時間
    - Y軸: 渣打馬完賽時間
    - 45° 對角線 (y=x) 表示兩場時間相同
    - 顏色: Diverging colormap 表示差值
    """

    name = "RepeatRunnerConsistency"
    description = "重複參賽者一致性散佈圖"
    filename = "repeat_runner_consistency.png"

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成一致性散佈圖"""
        if not matched_runners:
            logger.warning("無配對跑者資料")
            return None

        # 過濾有效資料
        valid_runners = self._filter_valid_runners(matched_runners)
        if not valid_runners:
            logger.warning("無有效配對跑者資料")
            return None

        taipei_name, scm_name = self._get_race_names(context)

        # 提取資料
        taipei_times = np.array([r.taipei_finish_seconds / 3600 for r in valid_runners])
        scm_times = np.array([r.scm_finish_seconds / 3600 for r in valid_runners])
        time_diffs = np.array([r.time_diff_seconds / 60 for r in valid_runners])  # 分鐘

        # 建立圖表
        fig, ax = plt.subplots(figsize=(10, 10))

        # 設定 colormap 範圍（以分鐘為單位）
        vmax = max(abs(time_diffs.min()), abs(time_diffs.max()))
        vmax = min(vmax, 60)  # 限制最大值為 60 分鐘

        # 繪製散佈圖
        scatter = ax.scatter(
            taipei_times,
            scm_times,
            c=time_diffs,
            cmap='RdYlGn_r',  # 紅=退步, 綠=進步
            vmin=-vmax,
            vmax=vmax,
            s=50,
            alpha=0.6,
            edgecolors='white',
            linewidths=0.5,
        )

        # 添加 colorbar
        cbar = plt.colorbar(scatter, ax=ax, shrink=0.8)
        cbar.set_label('時間差 (分鐘)\n負=進步, 正=退步', fontsize=11)

        # 計算軸範圍
        all_times = np.concatenate([taipei_times, scm_times])
        axis_min = max(2.0, np.floor(all_times.min() * 4) / 4 - 0.25)
        axis_max = min(6.5, np.ceil(all_times.max() * 4) / 4 + 0.25)

        # 繪製 45° 對角線 (y=x)
        ax.plot(
            [axis_min, axis_max],
            [axis_min, axis_max],
            'k--',
            linewidth=1.5,
            alpha=0.7,
            label='完全一致線 (y=x)',
        )

        # 設定軸範圍
        ax.set_xlim(axis_min, axis_max)
        ax.set_ylim(axis_min, axis_max)

        # 設定刻度（每 15-30 分鐘）
        tick_interval = 0.5  # 30 分鐘
        if (axis_max - axis_min) < 2:
            tick_interval = 0.25  # 15 分鐘

        ticks = np.arange(axis_min, axis_max + tick_interval, tick_interval)
        tick_labels = [f"{int(h)}:{int((h % 1) * 60):02d}" for h in ticks]

        ax.set_xticks(ticks)
        ax.set_xticklabels(tick_labels, fontsize=9, rotation=45)
        ax.set_yticks(ticks)
        ax.set_yticklabels(tick_labels, fontsize=9)

        # 設定標籤
        ax.set_xlabel(f'{taipei_name} 完賽時間 (HH:MM)', fontsize=12)
        ax.set_ylabel(f'{scm_name} 完賽時間 (HH:MM)', fontsize=12)

        # 確保等比例
        ax.set_aspect('equal')

        # 標題
        ax.set_title(
            '重複參賽者完賽時間一致性散佈圖',
            fontsize=16,
            fontweight='bold',
        )

        # 添加說明標註
        improved_count = sum(1 for r in valid_runners if r.improved)
        declined_count = sum(1 for r in valid_runners if r.declined)

        ax.text(
            0.02, 0.98,
            f'對角線上方: 退步 ({declined_count}人)\n對角線下方: 進步 ({improved_count}人)',
            transform=ax.transAxes,
            fontsize=10,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
        )

        # 添加相關係數（移到左下角避免與圖例重疊）
        corr = np.corrcoef(taipei_times, scm_times)[0, 1]
        ax.text(
            0.02, 0.02,
            f'相關係數: r = {corr:.3f}',
            transform=ax.transAxes,
            fontsize=10,
            verticalalignment='bottom',
            horizontalalignment='left',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
        )

        ax.legend(loc='upper right', fontsize=10)

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return output_path
