"""
僵屍超車分析處理器
Zombie Passing Analysis Chart Processor
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from loguru import logger

from .base_risk_chart import BaseRiskChartProcessor
from ....core.context import AnalysisContext


class ZombiePassingProcessor(BaseRiskChartProcessor):
    """
    Task 5: Zombie Passing Analysis (後段超車分析)

    分析後半程「淨超車人數」與「掉速程度」的關係
    暴衝型跑者在後半程被超越的人數
    """

    name = "ZombiePassing"
    description = "生成後段超車分析圖"
    filename = "task5_zombie_passing.png"

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        logger.info("生成 Task 5: Zombie Passing 圖表...")

        df = context.df
        if df is None:
            logger.warning("DataFrame 為空，跳過僵屍超車圖")
            return None

        # 檢查必要欄位
        required_cols = ['cp_30k_seconds', 'cp_finish_seconds', 'is_dnf']
        missing = [col for col in required_cols if col not in df.columns]
        if missing:
            logger.warning(f"缺少必要欄位: {missing}，跳過僵屍超車圖")
            return None

        # 過濾完賽者
        finishers = df[~df['is_dnf']].copy()

        if len(finishers) == 0:
            logger.warning("沒有完賽者資料，跳過僵屍超車圖")
            return None

        # 計算 30k 和終點的排名
        finishers['rank_at_30k'] = finishers['cp_30k_seconds'].rank()
        finishers['rank_at_finish'] = finishers['cp_finish_seconds'].rank()

        # 淨超車人數 (正值 = 超越他人, 負值 = 被超越)
        finishers['net_positions_gained'] = finishers['rank_at_30k'] - finishers['rank_at_finish']

        # 計算掉速程度 (後 12km 配速 / 前 30km 配速)
        finishers['pace_last_12k'] = (finishers['cp_finish_seconds'] - finishers['cp_30k_seconds']) / 12.195
        finishers['pace_first_30k'] = finishers['cp_30k_seconds'] / 30

        # 避免除零
        valid_mask = (finishers['pace_first_30k'] > 0) & (finishers['pace_last_12k'] > 0)
        finishers = finishers[valid_mask].copy()

        if len(finishers) == 0:
            logger.warning("沒有有效的配速資料，跳過僵屍超車圖")
            return None

        finishers['slowdown_ratio'] = finishers['pace_last_12k'] / finishers['pace_first_30k']

        # 按掉速程度分組
        slowdown_groups = self._create_slowdown_groups(finishers)

        # 儲存統計結果
        context.set_statistic('zombie_passing', slowdown_groups)

        # 建立圖表
        fig, ax = plt.subplots(figsize=(12, 8))

        groups = pd.DataFrame(slowdown_groups)
        x = np.arange(len(groups))
        width = 0.6

        # 顏色: 根據淨超車是正還是負
        colors = [
            self.COLORS['stable'] if g > 0 else self.COLORS['unstable']
            for g in groups['net_positions_gained']
        ]

        bars = ax.bar(x, groups['net_positions_gained'], width,
                      color=colors, alpha=0.8, edgecolor='black', linewidth=1.2)

        # 零線
        ax.axhline(y=0, color='black', linestyle='-', linewidth=1)

        # 標註數值
        for bar, val, count in zip(bars, groups['net_positions_gained'], groups['sample_count']):
            height = bar.get_height()
            va = 'bottom' if height >= 0 else 'top'
            offset = 3 if height >= 0 else -3

            ax.annotate(
                f'{val:+.1f}\n(n={count})',
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, offset), textcoords='offset points',
                ha='center', va=va, fontsize=11, fontweight='bold'
            )

        ax.set_xlabel('掉速程度分組', fontsize=14)
        ax.set_ylabel('平均淨超車人數\n(正=超越他人, 負=被超越)', fontsize=14)
        ax.set_title('後段超車分析: 誰是被追著跑的「僵屍」？\n(Zombie Passing Analysis: Who Gets Caught?)',
                     fontsize=18, fontweight='bold', pad=20)

        ax.set_xticks(x)
        ax.set_xticklabels(groups['slowdown_group'])
        ax.grid(True, alpha=0.3, axis='y')

        # 統計資訊框
        avg_positions = finishers['net_positions_gained'].mean()
        summary_text = (
            f"分析人數: {len(finishers):,}\n"
            f"平均淨超車: {avg_positions:+.1f} 名\n"
            f"掉速比率範圍: {finishers['slowdown_ratio'].min():.2f} - {finishers['slowdown_ratio'].max():.2f}"
        )
        props = dict(boxstyle='round', facecolor='wheat', alpha=0.5)
        ax.text(0.02, 0.98, summary_text, transform=ax.transAxes, fontsize=11,
                verticalalignment='top', horizontalalignment='left', bbox=props)

        plt.tight_layout()

        output_path = self.save_chart(fig, context)
        logger.info(f"Task 5 圖表已儲存: {output_path}")
        return output_path

    def _create_slowdown_groups(self, df: pd.DataFrame) -> list[dict]:
        """按掉速程度分組並計算統計"""
        # 定義掉速分組
        bins = [0, 1.0, 1.1, 1.2, 1.3, float('inf')]
        labels = ['加速\n(<1.0)', '維持\n(1.0-1.1)', '輕微掉速\n(1.1-1.2)',
                  '中度掉速\n(1.2-1.3)', '嚴重掉速\n(>1.3)']

        df['slowdown_group'] = pd.cut(
            df['slowdown_ratio'],
            bins=bins,
            labels=labels,
            include_lowest=True
        )

        results = []
        for label in labels:
            group_df = df[df['slowdown_group'] == label]
            if len(group_df) > 0:
                results.append({
                    'slowdown_group': label,
                    'net_positions_gained': float(group_df['net_positions_gained'].mean()),
                    'sample_count': len(group_df),
                })
            else:
                results.append({
                    'slowdown_group': label,
                    'net_positions_gained': 0.0,
                    'sample_count': 0,
                })

        return results
