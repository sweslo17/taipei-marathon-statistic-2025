"""
重複參賽者耐力係數 KDE 圖
Kernel Density Estimation plot for endurance index comparison
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy import stats
from loguru import logger

from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from .base_repeat import BaseRepeatRunnerProcessor


class RepeatRunnerEnduranceKDEProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者耐力係數 KDE 圖

    - X軸: 耐力係數 (0.85 - 1.40)
    - Y軸: 密度
    - 兩條 KDE 曲線:
      - 藍色: 台北馬耐力係數分布
      - 橙色: 渣打馬耐力係數分布
    - 垂直虛線: X = 1.0 (均速線)
    """

    name = "RepeatRunnerEnduranceKDE"
    description = "重複參賽者耐力係數 KDE 圖"
    filename = "repeat_runner_endurance_kde.png"

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成耐力係數 KDE 圖"""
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

        # 過濾異常值
        taipei_ei = taipei_ei[(taipei_ei >= 0.7) & (taipei_ei <= 1.8)]
        scm_ei = scm_ei[(scm_ei >= 0.7) & (scm_ei <= 1.8)]

        # 建立圖表
        fig, ax = plt.subplots(figsize=(12, 7))

        # 設定 X 軸範圍
        x_min, x_max = 0.85, 1.40
        x_range = np.linspace(x_min, x_max, 500)

        # 計算 KDE
        taipei_kde = stats.gaussian_kde(taipei_ei, bw_method='scott')
        scm_kde = stats.gaussian_kde(scm_ei, bw_method='scott')

        taipei_density = taipei_kde(x_range)
        scm_density = scm_kde(x_range)

        # 繪製 KDE 曲線
        ax.fill_between(
            x_range, taipei_density,
            alpha=0.3, color=self.TAIPEI_COLOR,
        )
        ax.plot(
            x_range, taipei_density,
            color=self.TAIPEI_COLOR, linewidth=2,
            label=f'{taipei_name} (半程=21.1km)',
        )

        ax.fill_between(
            x_range, scm_density,
            alpha=0.3, color=self.SCM_COLOR,
        )
        ax.plot(
            x_range, scm_density,
            color=self.SCM_COLOR, linewidth=2,
            label=f'{scm_name} (半程=20km)',
        )

        # 繪製垂直虛線 X = 1.0
        ax.axvline(
            x=1.0, color='gray', linestyle='--', linewidth=2, alpha=0.7,
            label='均速線 (1.0)',
        )

        # 設定軸範圍
        ax.set_xlim(x_min, x_max)
        ax.set_ylim(0, None)

        # 設定標籤
        ax.set_xlabel('耐力係數 (後半完成時間 / 前半完成時間)', fontsize=12)
        ax.set_ylabel('密度', fontsize=12)

        # 標題
        ax.set_title(
            '重複參賽者耐力係數分布比較 (KDE)',
            fontsize=16,
            fontweight='bold',
        )

        # 圖例
        ax.legend(loc='upper right', fontsize=11)

        # 添加統計摘要
        taipei_mean = np.mean(taipei_ei)
        taipei_median = np.median(taipei_ei)
        scm_mean = np.mean(scm_ei)
        scm_median = np.median(scm_ei)

        # 計算負分段比例 (< 1.0)
        taipei_neg_split = np.sum(taipei_ei < 1.0) / len(taipei_ei) * 100
        scm_neg_split = np.sum(scm_ei < 1.0) / len(scm_ei) * 100

        stats_text = (
            f'{taipei_name}:\n'
            f'  平均: {taipei_mean:.3f}, 中位數: {taipei_median:.3f}\n'
            f'  負分段率: {taipei_neg_split:.1f}%\n\n'
            f'{scm_name}:\n'
            f'  平均: {scm_mean:.3f}, 中位數: {scm_median:.3f}\n'
            f'  負分段率: {scm_neg_split:.1f}%'
        )

        ax.text(
            0.02, 0.98, stats_text,
            transform=ax.transAxes,
            fontsize=10,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9),
        )

        # 添加區域標籤
        ax.text(0.88, 0.5, '負分段\n(< 1.0)', transform=ax.transAxes,
                fontsize=10, ha='center', color='green', alpha=0.7)
        ax.text(1.12, 0.5, '掉速\n(> 1.0)', transform=ax.transAxes,
                fontsize=10, ha='center', color='red', alpha=0.7)

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return output_path
