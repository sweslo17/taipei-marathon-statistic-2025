"""
重複參賽者策略象限圖 (Strategy Quadrant)
Quadrant plot showing endurance index changes between two races
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from .base_repeat import BaseRepeatRunnerProcessor


class RepeatRunnerStrategyQuadrantProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者策略象限圖

    - X軸: 台北馬耐力係數
    - Y軸: 渣打馬耐力係數
    - 輔助線: X=1.1, Y=1.1 (失速閾值)
    - 四象限:
      - 左下: 雙場穩定型 (兩場都是負分段或均速)
      - 右上: 雙場失速型 (兩場都掉速)
      - 右下: 修正策略型 (台北掉速，渣打穩定)
      - 左上: 策略失誤型 (台北穩定，渣打掉速)
    """

    name = "RepeatRunnerStrategyQuadrant"
    description = "重複參賽者策略象限圖"
    filename = "repeat_runner_strategy_quadrant.png"

    # 失速閾值：耐力係數超過此值視為失速
    FADE_THRESHOLD = 1.1

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成策略象限圖"""
        if not matched_runners:
            logger.warning("無配對跑者資料")
            return None

        # 過濾有效資料
        valid_runners = self._filter_valid_runners(matched_runners)
        if not valid_runners:
            logger.warning("無有效配對跑者資料")
            return None

        taipei_name, scm_name = self._get_race_names(context)

        # 提取耐力係數
        taipei_ei = np.array([r.taipei_endurance_index for r in valid_runners])
        scm_ei = np.array([r.scm_endurance_index for r in valid_runners])

        # 建立圖表
        fig, ax = plt.subplots(figsize=(10, 10))

        # 決定使用散佈圖或 hexbin
        n_runners = len(valid_runners)
        if n_runners > 500:
            # 人數多時使用 hexbin
            hb = ax.hexbin(
                taipei_ei, scm_ei,
                gridsize=30,
                cmap='YlOrRd',
                mincnt=1,
            )
            plt.colorbar(hb, ax=ax, label='人數')
        else:
            # 散佈圖，顏色依完賽時間
            times = np.array([r.taipei_finish_seconds / 3600 for r in valid_runners])
            scatter = ax.scatter(
                taipei_ei, scm_ei,
                c=times,
                cmap='viridis',
                s=40,
                alpha=0.6,
                edgecolors='white',
                linewidths=0.3,
            )
            cbar = plt.colorbar(scatter, ax=ax, shrink=0.8)
            cbar.set_label('台北馬完賽時間 (小時)', fontsize=10)

        # 計算軸範圍
        all_ei = np.concatenate([taipei_ei, scm_ei])
        axis_min = max(0.85, np.percentile(all_ei, 1) - 0.05)
        axis_max = min(1.50, np.percentile(all_ei, 99) + 0.05)

        # 繪製輔助線 (失速閾值)
        threshold = self.FADE_THRESHOLD
        ax.axvline(x=threshold, color='gray', linestyle='--', linewidth=1.5, alpha=0.7)
        ax.axhline(y=threshold, color='gray', linestyle='--', linewidth=1.5, alpha=0.7)

        # 設定軸範圍
        ax.set_xlim(axis_min, axis_max)
        ax.set_ylim(axis_min, axis_max)

        # 確保等比例
        ax.set_aspect('equal')

        # 設定標籤
        ax.set_xlabel(f'{taipei_name} 耐力係數 (後半/前半)', fontsize=12)
        ax.set_ylabel(f'{scm_name} 耐力係數 (後半/前半)', fontsize=12)

        # 添加象限標籤
        # 計算各象限人數 (使用失速閾值)
        q1 = sum(1 for t, s in zip(taipei_ei, scm_ei) if t < threshold and s < threshold)  # 左下
        q2 = sum(1 for t, s in zip(taipei_ei, scm_ei) if t >= threshold and s >= threshold)  # 右上
        q3 = sum(1 for t, s in zip(taipei_ei, scm_ei) if t >= threshold and s < threshold)  # 右下
        q4 = sum(1 for t, s in zip(taipei_ei, scm_ei) if t < threshold and s >= threshold)  # 左上

        # 象限標籤位置
        label_offset = (axis_max - axis_min) * 0.1
        label_alpha = 0.7

        # 左下 - 雙場穩定型
        ax.text(
            axis_min + label_offset, axis_min + label_offset,
            f'雙場穩定型\n({q1}人, {q1/n_runners*100:.1f}%)',
            fontsize=10, ha='left', va='bottom',
            color='#2E7D32', fontweight='bold', alpha=label_alpha,
        )

        # 右上 - 雙場失速型
        ax.text(
            axis_max - label_offset, axis_max - label_offset,
            f'雙場失速型\n({q2}人, {q2/n_runners*100:.1f}%)',
            fontsize=10, ha='right', va='top',
            color='#C62828', fontweight='bold', alpha=label_alpha,
        )

        # 右下 - 修正策略型
        ax.text(
            axis_max - label_offset, axis_min + label_offset,
            f'修正策略型\n({q3}人, {q3/n_runners*100:.1f}%)',
            fontsize=10, ha='right', va='bottom',
            color='#1565C0', fontweight='bold', alpha=label_alpha,
        )

        # 左上 - 策略失誤型
        ax.text(
            axis_min + label_offset, axis_max - label_offset,
            f'策略失誤型\n({q4}人, {q4/n_runners*100:.1f}%)',
            fontsize=10, ha='left', va='top',
            color='#F57C00', fontweight='bold', alpha=label_alpha,
        )

        # 標題
        ax.set_title(
            f'重複參賽者配速策略變化 (Strategy Quadrant)\n耐力係數 < {threshold} = 穩定配速, ≥ {threshold} = 失速',
            fontsize=14,
            fontweight='bold',
        )

        # 添加說明
        ax.text(
            0.98, 0.02,
            '註: 台北馬半程基準=21.097km (CP5)\n     渣打馬半程基準=20km (CP2)',
            transform=ax.transAxes,
            fontsize=9,
            verticalalignment='bottom',
            horizontalalignment='right',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
        )

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return output_path
