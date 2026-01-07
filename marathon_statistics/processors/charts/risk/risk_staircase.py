"""
風險階梯圖處理器
Risk Staircase Chart Processor
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from loguru import logger

from .base_risk_chart import BaseRiskChartProcessor
from ....core.context import AnalysisContext


class RiskStaircaseProcessor(BaseRiskChartProcessor):
    """
    Task 1: 前半程配速執行力與崩盤風險
    (Pacing Discipline vs. Crash Risk)

    Combo Chart with Dual Axis:
    - Left Y-Axis (Bar): DNF 機率 (%)
    - Right Y-Axis (Line): 平均掉速幅度 (倍數)
    """

    name = "RiskStaircase"
    description = "生成風險階梯圖（穩定度 vs DNF 率）"
    filename = "task1_risk_staircase.png"

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        logger.info("生成 Task 1: Risk Staircase 圖表...")

        df = context.df
        if df is None or 'stability_level' not in df.columns:
            logger.warning("缺少穩定度分組資料，跳過風險階梯圖")
            return None

        # 按穩定度等級計算統計
        stats_by_level = []

        for level in range(1, 6):
            level_df = df[df['stability_level'] == level]
            total = len(level_df)
            dnf_count = level_df['is_dnf'].sum() if 'is_dnf' in df.columns else 0
            dnf_rate = (dnf_count / total * 100) if total > 0 else 0

            # 完賽者的平均配速衰退
            finishers = level_df[~level_df['is_dnf']] if 'is_dnf' in df.columns else level_df
            avg_pace_decay = np.nan
            if 'pace_decay_ratio' in df.columns and len(finishers) > 0:
                avg_pace_decay = finishers['pace_decay_ratio'].mean()

            stats_by_level.append({
                'level': level,
                'total': total,
                'dnf_count': dnf_count,
                'dnf_rate': dnf_rate,
                'avg_pace_decay': avg_pace_decay
            })

        stats_df = pd.DataFrame(stats_by_level)

        # 儲存統計結果
        context.set_statistic('risk_staircase', stats_df.to_dict('records'))

        # 建立圖表
        fig, ax1 = plt.subplots(figsize=(12, 8))

        x = np.arange(5)
        width = 0.6

        # 長條圖 - DNF 率
        bars = ax1.bar(
            x, stats_df['dnf_rate'], width,
            color=self.COLORS['gradient'], alpha=0.8,
            edgecolor='black', linewidth=1.2
        )

        ax1.set_xlabel('配速穩定度分級\n(Level 1=精準, Level 5=混亂)', fontsize=14)
        ax1.set_ylabel('DNF 機率 (%)', fontsize=14, color=self.COLORS['secondary'])
        ax1.tick_params(axis='y', labelcolor=self.COLORS['secondary'])
        ax1.set_xticks(x)
        ax1.set_xticklabels([
            'Level 1\n(執行最精準)',
            'Level 2',
            'Level 3',
            'Level 4',
            'Level 5\n(執行最混亂)'
        ])

        # 在長條上標註數值
        for bar, rate, count in zip(bars, stats_df['dnf_rate'], stats_df['dnf_count']):
            height = bar.get_height()
            ax1.annotate(
                f'{rate:.1f}%\n(n={count})',
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 5), textcoords='offset points',
                ha='center', fontsize=11, fontweight='bold'
            )

        # 第二軸 - 配速衰退
        ax2 = ax1.twinx()
        valid_decay = stats_df['avg_pace_decay'].dropna()

        if len(valid_decay) > 0:
            ax2.plot(
                x[:len(valid_decay)],
                stats_df['avg_pace_decay'][:len(valid_decay)],
                '-o', color=self.COLORS['primary'],
                linewidth=3, markersize=10, label='平均掉速幅度'
            )
            ax2.set_ylabel('平均掉速幅度 (後半/前半)', fontsize=14, color=self.COLORS['primary'])
            ax2.tick_params(axis='y', labelcolor=self.COLORS['primary'])

            # 加入基準線 (1.0 = 無掉速)
            ax2.axhline(y=1.0, color='gray', linestyle='--', alpha=0.5, label='理想配速 (無掉速)')
            ax2.legend(loc='upper left', fontsize=11)

        # 標題
        ax1.set_title(
            '前半程配速執行力 vs 崩盤風險\n(Pacing Discipline vs. DNF Risk)',
            fontsize=18, fontweight='bold', pad=20
        )

        ax1.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()

        output_path = self.save_chart(fig, context)
        logger.info(f"Task 1 圖表已儲存: {output_path}")
        return output_path
