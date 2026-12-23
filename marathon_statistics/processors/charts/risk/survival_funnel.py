"""
存活漏斗圖處理器
Survival Funnel Chart Processor
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from loguru import logger

from .base_risk_chart import BaseRiskChartProcessor
from ....core.context import AnalysisContext


class SurvivalFunnelProcessor(BaseRiskChartProcessor):
    """
    Task 4: DNF Survival Funnel (賽道生存漏斗圖)

    顯示各檢查點的跑者存活率
    """

    name = "SurvivalFunnel"
    description = "生成賽道存活漏斗圖"
    filename = "task4_survival_funnel.png"

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        logger.info("生成 Task 4: Survival Funnel 圖表...")

        df = context.df
        if df is None:
            logger.warning("DataFrame 為空，跳過存活漏斗圖")
            return None

        # 定義檢查點
        checkpoints = [
            ('5k', 5),
            ('10k', 10),
            ('15k', 15),
            ('20k', 20),
            ('21k', 21.097),
            ('25k', 25),
            ('30k', 30),
            ('35k', 35),
            ('40k', 40),
            ('finish', 42.195)
        ]

        total_runners = len(df)
        survival_data = []

        # 起點
        survival_data.append({
            'checkpoint': '起點',
            'distance': 0,
            'active_runners': total_runners,
            'survival_rate': 100.0,
            'dnf_at_segment': 0
        })

        prev_active = total_runners

        for cp_name, distance in checkpoints:
            col_name = f'cp_{cp_name}_seconds'
            if col_name not in df.columns:
                continue

            active_at_cp = df[col_name].notna().sum()
            dnf_at_segment = prev_active - active_at_cp

            survival_data.append({
                'checkpoint': cp_name.upper() if cp_name != 'finish' else '終點',
                'distance': distance,
                'active_runners': int(active_at_cp),
                'survival_rate': float(active_at_cp / total_runners * 100),
                'dnf_at_segment': int(dnf_at_segment)
            })

            prev_active = active_at_cp

        survival_df = pd.DataFrame(survival_data)

        # 儲存統計結果
        context.set_statistic('survival_funnel', survival_df.to_dict('records'))

        # 找最大流失區段
        survival_df['drop_rate'] = survival_df['dnf_at_segment'] / total_runners * 100
        max_drop_idx = survival_df['drop_rate'].idxmax()
        max_drop_segment = survival_df.iloc[max_drop_idx]

        # 建立圖表 (雙子圖)
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 12),
                                        gridspec_kw={'height_ratios': [2, 1]})

        # ===== 上圖: 存活曲線 =====
        ax1.fill_between(survival_df['distance'], 0, survival_df['active_runners'],
                         alpha=0.4, color=self.COLORS['primary'])
        ax1.plot(survival_df['distance'], survival_df['active_runners'],
                 '-o', color=self.COLORS['primary'], linewidth=3, markersize=8)

        # 標註百分比
        for idx, row in survival_df.iterrows():
            if row['distance'] > 0:
                ax1.annotate(
                    f"{row['survival_rate']:.1f}%\n({row['active_runners']:,})",
                    xy=(row['distance'], row['active_runners']),
                    xytext=(0, 15), textcoords='offset points',
                    ha='center', fontsize=9, fontweight='bold'
                )

        # 標示最大流失區段
        if max_drop_segment['distance'] > 0 and max_drop_idx > 0:
            prev_row = survival_df.iloc[max_drop_idx - 1]
            ax1.fill_between(
                [prev_row['distance'], max_drop_segment['distance']],
                [prev_row['active_runners'], max_drop_segment['active_runners']],
                0,
                alpha=0.3, color=self.COLORS['secondary'],
                label=f"最大流失區間 ({max_drop_segment['drop_rate']:.1f}%)"
            )

        ax1.set_ylabel('倖存跑者人數', fontsize=14)
        ax1.set_title(f'{context.race_config.name} 賽道倖存者分析\n(Course Survival Analysis)',
                      fontsize=18, fontweight='bold', pad=20)
        ax1.set_xlim(-1, 44)
        ax1.set_ylim(0, total_runners * 1.15)
        ax1.legend(loc='upper right', fontsize=12)
        ax1.grid(True, alpha=0.3, axis='y')

        # 統計資訊框
        total_dnf = total_runners - survival_df.iloc[-1]['active_runners']
        dnf_rate = total_dnf / total_runners * 100
        summary_text = (
            f"總參賽人數: {total_runners:,}\n"
            f"完賽人數: {survival_df.iloc[-1]['active_runners']:,}\n"
            f"DNF 人數: {total_dnf:,} ({dnf_rate:.1f}%)"
        )
        props = dict(boxstyle='round', facecolor='wheat', alpha=0.5)
        ax1.text(0.98, 0.98, summary_text, transform=ax1.transAxes, fontsize=12,
                 verticalalignment='top', horizontalalignment='right', bbox=props)

        # ===== 下圖: 各區段 DNF 人數 =====
        segment_data = survival_df[survival_df['distance'] > 0].copy()
        colors_bar = [self.COLORS['secondary'] if row['distance'] == max_drop_segment['distance']
                      else self.COLORS['primary'] for _, row in segment_data.iterrows()]

        bars = ax2.bar(segment_data['distance'], segment_data['dnf_at_segment'],
                       width=3, color=colors_bar, alpha=0.7, edgecolor='black')

        # 標註數值
        for bar, dnf in zip(bars, segment_data['dnf_at_segment']):
            if dnf > 0:
                ax2.annotate(
                    str(int(dnf)),
                    xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 3), textcoords='offset points',
                    ha='center', fontsize=10, fontweight='bold'
                )

        ax2.set_xlabel('賽道距離 (km)', fontsize=14)
        ax2.set_ylabel('該區段 DNF 人數', fontsize=14)
        ax2.set_title('各區段 DNF 人數分佈', fontsize=14, fontweight='bold')
        ax2.set_xticks(segment_data['distance'])
        ax2.set_xticklabels(segment_data['checkpoint'], rotation=45, ha='right')
        ax2.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()

        output_path = self.save_chart(fig, context)
        logger.info(f"Task 4 圖表已儲存: {output_path}")
        return output_path
