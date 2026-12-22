"""
重複參賽者摘要統計圖 (Summary Statistics)
Summary chart showing improvement/decline proportions and magnitudes
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from .base_repeat import BaseRepeatRunnerProcessor


class RepeatRunnerSummaryStatsProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者摘要統計圖

    簡潔的兩欄式設計：
    - 左側：大型圓餅圖顯示進步/退步/持平比例
    - 右側：蝴蝶圖 (背靠背長條圖) 顯示進步與退步的幅度分布
    """

    name = "RepeatRunnerSummaryStats"
    description = "重複參賽者摘要統計圖"
    filename = "repeat_runner_summary_stats.png"

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成摘要統計圖"""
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

        # 分類跑者
        improved_diffs = time_diffs[time_diffs < -2]  # 進步 > 2分鐘
        declined_diffs = time_diffs[time_diffs > 2]   # 退步 > 2分鐘
        unchanged_diffs = time_diffs[(time_diffs >= -2) & (time_diffs <= 2)]

        n_total = len(valid_runners)
        n_improved = len(improved_diffs)
        n_declined = len(declined_diffs)
        n_unchanged = len(unchanged_diffs)

        # 計算統計值
        mean_improved = abs(np.mean(improved_diffs)) if n_improved > 0 else 0
        mean_declined = np.mean(declined_diffs) if n_declined > 0 else 0
        median_improved = abs(np.median(improved_diffs)) if n_improved > 0 else 0
        median_declined = np.median(declined_diffs) if n_declined > 0 else 0
        max_improved = abs(np.min(improved_diffs)) if n_improved > 0 else 0
        max_declined = np.max(declined_diffs) if n_declined > 0 else 0
        overall_mean = np.mean(time_diffs)

        # 建立圖表 (1x2 佈局)
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 7))

        # ========== 左側：大型圓餅圖 ==========
        sizes = [n_improved, n_unchanged, n_declined]
        colors = [self.IMPROVED_COLOR, self.UNCHANGED_COLOR, self.DECLINED_COLOR]

        wedges, texts, autotexts = ax1.pie(
            sizes,
            colors=colors,
            autopct=lambda pct: f'{pct:.1f}%',
            startangle=90,
            wedgeprops=dict(width=0.6, edgecolor='white', linewidth=2),
            pctdistance=0.75,
            textprops={'fontsize': 14, 'fontweight': 'bold'},
        )

        # 中心文字
        ax1.text(
            0, 0,
            f'{n_total}\n人',
            ha='center', va='center',
            fontsize=24, fontweight='bold',
        )

        # 圖例放在圖下方
        legend_labels = [
            f'進步 ({n_improved}人)',
            f'持平 ({n_unchanged}人)',
            f'退步 ({n_declined}人)',
        ]
        ax1.legend(
            wedges, legend_labels,
            loc='upper center',
            bbox_to_anchor=(0.5, -0.02),
            ncol=3,
            fontsize=11,
            frameon=False,
        )

        # 在圓餅圖右側添加統計摘要
        summary_text = (
            f'整體平均: {overall_mean:+.1f} 分鐘\n'
            f'──────────────\n'
            f'進步者平均: {mean_improved:.1f} 分鐘\n'
            f'退步者平均: +{mean_declined:.1f} 分鐘'
        )
        ax1.text(
            1.02, 0.5, summary_text,
            transform=ax1.transAxes,
            fontsize=11,
            va='center',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9, edgecolor='gray'),
        )

        ax1.set_title(
            '進步/退步/持平比例',
            fontsize=16, fontweight='bold', pad=15,
        )

        # ========== 右側：蝴蝶圖 (背靠背直方圖) ==========
        # 設定 bins
        bin_width = 5
        max_range = max(max_improved, max_declined, 60)
        bins = np.arange(0, max_range + bin_width, bin_width)

        # 計算直方圖
        improved_hist, _ = np.histogram(np.abs(improved_diffs), bins=bins)
        declined_hist, _ = np.histogram(declined_diffs, bins=bins)

        # 繪製背靠背長條圖
        y_pos = (bins[:-1] + bins[1:]) / 2  # bin 中心點
        bar_height = bin_width * 0.8

        # 進步者 (左側，負值)
        ax2.barh(
            y_pos, -improved_hist,
            height=bar_height,
            color=self.IMPROVED_COLOR,
            edgecolor='white',
            linewidth=0.5,
            label=f'進步 (n={n_improved})',
        )

        # 退步者 (右側，正值)
        ax2.barh(
            y_pos, declined_hist,
            height=bar_height,
            color=self.DECLINED_COLOR,
            edgecolor='white',
            linewidth=0.5,
            label=f'退步 (n={n_declined})',
        )

        # 中線
        ax2.axvline(x=0, color='black', linewidth=1.5)

        # 設定軸
        max_count = max(improved_hist.max(), declined_hist.max()) * 1.15
        ax2.set_xlim(-max_count, max_count)
        ax2.set_ylim(0, max(60, max_range))

        # X 軸標籤改為絕對值
        xticks = ax2.get_xticks()
        ax2.set_xticklabels([f'{abs(int(x))}' for x in xticks])

        ax2.set_xlabel('人數', fontsize=12)
        ax2.set_ylabel('時間變化幅度 (分鐘)', fontsize=12)

        # 添加方向標籤
        ax2.text(
            -max_count * 0.5, -3,
            '← 進步',
            ha='center', fontsize=12, fontweight='bold',
            color=self.IMPROVED_COLOR,
        )
        ax2.text(
            max_count * 0.5, -3,
            '退步 →',
            ha='center', fontsize=12, fontweight='bold',
            color=self.DECLINED_COLOR,
        )

        # 添加統計標註線
        # 進步者平均與中位數
        if n_improved > 0:
            ax2.axhline(
                y=mean_improved, xmin=0, xmax=0.5,
                color=self.IMPROVED_COLOR, linestyle='--', linewidth=2, alpha=0.8,
            )
            ax2.text(
                -max_count * 0.95, mean_improved,
                f'平均 {mean_improved:.1f}',
                fontsize=9, va='center', color=self.IMPROVED_COLOR, fontweight='bold',
            )

        # 退步者平均與中位數
        if n_declined > 0:
            ax2.axhline(
                y=mean_declined, xmin=0.5, xmax=1,
                color=self.DECLINED_COLOR, linestyle='--', linewidth=2, alpha=0.8,
            )
            ax2.text(
                max_count * 0.95, mean_declined,
                f'平均 {mean_declined:.1f}',
                fontsize=9, va='center', ha='right',
                color=self.DECLINED_COLOR, fontweight='bold',
            )

        ax2.set_title(
            '進步/退步幅度分布',
            fontsize=16, fontweight='bold', pad=15,
        )

        ax2.legend(loc='upper right', fontsize=10)

        # 主標題
        fig.suptitle(
            f'重複參賽者表現變化摘要 ({scm_name} vs {taipei_name})',
            fontsize=18,
            fontweight='bold',
            y=1.02,
        )

        plt.tight_layout()

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return output_path
