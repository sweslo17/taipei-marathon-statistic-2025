"""
重複參賽者分段配速箱型圖
Boxplot comparing pacing by segment between two races
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from .base_repeat import BaseRepeatRunnerProcessor


class RepeatRunnerSegmentBoxplotProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者分段配速箱型圖

    分段定義:
    | 分段     | 台北馬          | 渣打馬          |
    |----------|-----------------|-----------------|
    | 巡航期   | 0-21K (CP1-5)   | 0-20K (CP1-2)   |
    | 過渡期   | 21-30K (CP5-8)  | 20-30.8K (CP2-3)|
    | 決勝期   | 30-42K (CP8-11) | 30.8-42K (CP3-4)|

    - X軸: 三個分段
    - Y軸: 配速 (MM:SS/km)
    - 每分段兩個箱子 (台北藍、渣打橙)
    """

    name = "RepeatRunnerSegmentBoxplot"
    description = "重複參賽者分段配速箱型圖"
    filename = "repeat_runner_segment_boxplot.png"

    SEGMENT_NAMES = ['巡航期', '過渡期', '決勝期']

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成分段配速箱型圖"""
        # 過濾有完整分段資料的跑者
        valid_runners = [
            r for r in matched_runners
            if r.taipei_segments is not None and r.scm_segments is not None
        ]

        if len(valid_runners) < 10:
            logger.warning(f"分段資料不足: 只有 {len(valid_runners)} 位跑者有完整資料")
            return None

        taipei_name, scm_name = self._get_race_names(context)

        # 準備資料
        taipei_data = {
            'cruise': [],
            'transition': [],
            'final': [],
        }
        scm_data = {
            'cruise': [],
            'transition': [],
            'final': [],
        }

        for runner in valid_runners:
            for key in ['cruise', 'transition', 'final']:
                if runner.taipei_segments and key in runner.taipei_segments:
                    taipei_data[key].append(runner.taipei_segments[key])
                if runner.scm_segments and key in runner.scm_segments:
                    scm_data[key].append(runner.scm_segments[key])

        # 建立圖表
        fig, ax = plt.subplots(figsize=(12, 8))

        # 準備箱型圖資料
        positions_taipei = [0.8, 1.8, 2.8]
        positions_scm = [1.2, 2.2, 3.2]

        # 繪製台北馬箱型圖
        bp_taipei = ax.boxplot(
            [taipei_data['cruise'], taipei_data['transition'], taipei_data['final']],
            positions=positions_taipei,
            widths=0.35,
            patch_artist=True,
            boxprops=dict(facecolor=self.TAIPEI_COLOR, alpha=0.7),
            medianprops=dict(color='black', linewidth=2),
            whiskerprops=dict(color=self.TAIPEI_COLOR),
            capprops=dict(color=self.TAIPEI_COLOR),
            flierprops=dict(marker='o', markerfacecolor=self.TAIPEI_COLOR, markersize=3, alpha=0.5),
        )

        # 繪製渣打馬箱型圖
        bp_scm = ax.boxplot(
            [scm_data['cruise'], scm_data['transition'], scm_data['final']],
            positions=positions_scm,
            widths=0.35,
            patch_artist=True,
            boxprops=dict(facecolor=self.SCM_COLOR, alpha=0.7),
            medianprops=dict(color='black', linewidth=2),
            whiskerprops=dict(color=self.SCM_COLOR),
            capprops=dict(color=self.SCM_COLOR),
            flierprops=dict(marker='o', markerfacecolor=self.SCM_COLOR, markersize=3, alpha=0.5),
        )

        # 設定 X 軸
        ax.set_xticks([1, 2, 3])
        ax.set_xticklabels(self.SEGMENT_NAMES, fontsize=12)
        ax.set_xlim(0.3, 3.7)

        # Y 軸刻度（配速，秒/公里）
        y_min = min(
            min(min(d) for d in taipei_data.values() if d),
            min(min(d) for d in scm_data.values() if d),
        )
        y_max = max(
            max(max(d) for d in taipei_data.values() if d),
            max(max(d) for d in scm_data.values() if d),
        )

        # 轉換為分鐘並留餘裕
        y_min_min = max(3, int(y_min / 60) - 0.5)
        y_max_min = min(10, int(y_max / 60) + 1)

        # 設定 Y 軸刻度 (30秒間隔)
        y_ticks_sec = np.arange(y_min_min * 60, y_max_min * 60 + 30, 30)
        y_labels = [f"{int(s // 60)}:{int(s % 60):02d}" for s in y_ticks_sec]

        ax.set_yticks(y_ticks_sec)
        ax.set_yticklabels(y_labels, fontsize=10)
        ax.set_ylim(y_min_min * 60 - 15, y_max_min * 60 + 15)

        # 設定標籤
        ax.set_xlabel('賽事分段', fontsize=12)
        ax.set_ylabel('配速 (MM:SS/km)', fontsize=12)

        # 標題
        ax.set_title(
            '重複參賽者分段配速比較',
            fontsize=16,
            fontweight='bold',
        )

        # 圖例
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor=self.TAIPEI_COLOR, alpha=0.7, edgecolor='black', label=taipei_name),
            Patch(facecolor=self.SCM_COLOR, alpha=0.7, edgecolor='black', label=scm_name),
        ]
        ax.legend(handles=legend_elements, loc='upper left', fontsize=11)

        # 添加分段說明
        segment_info = (
            '分段定義:\n'
            f'  {taipei_name}: 0-21K, 21-30K, 30-42K\n'
            f'  {scm_name}: 0-20K, 20-30.8K, 30.8-42K'
        )
        ax.text(
            0.98, 0.98, segment_info,
            transform=ax.transAxes,
            fontsize=9,
            verticalalignment='top',
            horizontalalignment='right',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9),
        )

        # 添加人數標註
        ax.text(
            0.02, 0.02, f'有效樣本數: {len(valid_runners)}',
            transform=ax.transAxes,
            fontsize=10,
            verticalalignment='bottom',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9),
        )

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return output_path
