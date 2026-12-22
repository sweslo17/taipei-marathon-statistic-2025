"""
重複參賽者 Bland-Altman 圖
Bland-Altman plot for comparing finish times between two races
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from .base_repeat import BaseRepeatRunnerProcessor


class RepeatRunnerBlandAltmanProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者 Bland-Altman 圖

    用於評估兩次測量的一致性：
    - X軸: 兩場平均值 (Taipei + SCM) / 2
    - Y軸: 差值 (SCM - Taipei)，單位: 分鐘
    - 輔助線:
      - Y = 0 (無差異)
      - Y = mean(diff) (系統偏差)
      - Y = mean ± 1.96*SD (95% 一致性界限，虛線)
    """

    name = "RepeatRunnerBlandAltman"
    description = "重複參賽者 Bland-Altman 圖"
    filename = "repeat_runner_bland_altman.png"

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成 Bland-Altman 圖"""
        if not matched_runners:
            logger.warning("無配對跑者資料")
            return None

        # 過濾有效資料
        valid_runners = self._filter_valid_runners(matched_runners)
        if not valid_runners:
            logger.warning("無有效配對跑者資料")
            return None

        taipei_name, scm_name = self._get_race_names(context)

        # 計算平均值和差值 (以分鐘為單位)
        taipei_mins = np.array([r.taipei_finish_seconds / 60 for r in valid_runners])
        scm_mins = np.array([r.scm_finish_seconds / 60 for r in valid_runners])

        means = (taipei_mins + scm_mins) / 2
        diffs = scm_mins - taipei_mins  # 正值=退步, 負值=進步

        # 計算統計值
        mean_diff = np.mean(diffs)
        std_diff = np.std(diffs, ddof=1)
        upper_limit = mean_diff + 1.96 * std_diff
        lower_limit = mean_diff - 1.96 * std_diff

        # 建立圖表
        fig, ax = plt.subplots(figsize=(12, 8))

        # 繪製散佈圖
        scatter = ax.scatter(
            means, diffs,
            c=diffs,
            cmap='RdYlGn_r',
            vmin=-60,
            vmax=60,
            s=40,
            alpha=0.6,
            edgecolors='white',
            linewidths=0.3,
        )

        # 添加 colorbar
        cbar = plt.colorbar(scatter, ax=ax, shrink=0.8)
        cbar.set_label('時間差 (分鐘)', fontsize=10)

        # X 軸範圍
        x_min = means.min() - 10
        x_max = means.max() + 10

        # 繪製輔助線
        # Y = 0 (無差異線)
        ax.axhline(y=0, color='gray', linestyle='-', linewidth=1, alpha=0.7, label='無差異')

        # Y = mean (系統偏差)
        ax.axhline(
            y=mean_diff, color='#E53935', linestyle='-', linewidth=2,
            label=f'平均偏差 ({mean_diff:+.1f} 分鐘)',
        )

        # Y = mean ± 1.96*SD (95% 一致性界限)
        ax.axhline(
            y=upper_limit, color='#E53935', linestyle='--', linewidth=1.5, alpha=0.7,
            label=f'95% 上界 ({upper_limit:+.1f} 分鐘)',
        )
        ax.axhline(
            y=lower_limit, color='#E53935', linestyle='--', linewidth=1.5, alpha=0.7,
            label=f'95% 下界 ({lower_limit:+.1f} 分鐘)',
        )

        # 設定軸範圍
        ax.set_xlim(x_min, x_max)

        # Y 軸留更多空間顯示界限
        y_margin = max(abs(upper_limit), abs(lower_limit)) * 1.3
        ax.set_ylim(-y_margin, y_margin)

        # X 軸刻度轉換為 HH:MM 格式
        x_ticks = np.arange(np.ceil(x_min / 30) * 30, np.floor(x_max / 30) * 30 + 30, 30)
        x_labels = [f"{int(m // 60)}:{int(m % 60):02d}" for m in x_ticks]
        ax.set_xticks(x_ticks)
        ax.set_xticklabels(x_labels, fontsize=10)

        # 設定標籤
        ax.set_xlabel('兩場完賽時間平均值 (HH:MM)', fontsize=12)
        ax.set_ylabel(f'時間差 ({scm_name} - {taipei_name}) (分鐘)\n正值=退步, 負值=進步', fontsize=12)

        # 標題
        ax.set_title(
            'Bland-Altman 圖: 重複參賽者完賽時間一致性分析',
            fontsize=16,
            fontweight='bold',
        )

        # 圖例
        ax.legend(loc='upper left', fontsize=10)

        # 添加統計摘要
        out_of_bounds = sum(1 for d in diffs if d > upper_limit or d < lower_limit)
        out_pct = out_of_bounds / len(diffs) * 100

        stats_text = (
            f'樣本數: {len(diffs)}\n'
            f'平均差異: {mean_diff:+.1f} 分鐘\n'
            f'標準差: {std_diff:.1f} 分鐘\n'
            f'95% 界限外: {out_of_bounds} 人 ({out_pct:.1f}%)'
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
