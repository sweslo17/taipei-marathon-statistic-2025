"""
國籍分布圖表處理器
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ...core.context import AnalysisContext
from ...constants import COUNTRY_NAMES, TAIWAN_CODES
from ...utils.chart_utils import FontSizes
from .base_chart import BaseChartProcessor


class NationalityDistributionProcessor(BaseChartProcessor):
    """國籍分布圓餅圖處理器"""

    name = "NationalityDistribution"
    description = "繪製國籍分布圓餅圖"
    filename = "nationality_distribution.png"

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        df = context.df
        use_chinese = context.use_chinese

        # 統計各國籍人數
        country_counts = df['country'].value_counts()

        # 分離台灣和外國跑者
        tw_count = sum(country_counts.get(code, 0) for code in TAIWAN_CODES)
        foreign_counts = country_counts.drop(TAIWAN_CODES, errors='ignore')
        foreign_total = foreign_counts.sum()

        # 儲存統計結果
        context.set_statistic('nationality', {
            'taiwan_count': tw_count,
            'foreign_total': foreign_total,
            'foreign_breakdown': foreign_counts.head(10).to_dict(),
        })

        # 繪製圖表
        fig, axes = plt.subplots(1, 2, figsize=(14, 7))

        # 左圖：台灣 vs 外國跑者比例
        ax1 = axes[0]
        labels1 = ['台灣', '外國'] if use_chinese else ['Taiwan', 'Foreign']
        sizes1 = [tw_count, foreign_total]
        colors1 = ['#4CAF50', '#FF9800']
        explode1 = (0, 0.05)

        ax1.pie(
            sizes1, explode=explode1, labels=labels1, colors=colors1,
            autopct=lambda pct: f'{pct:.1f}%\n({int(pct/100*sum(sizes1)):,}人)',
            startangle=90, textprops={'fontsize': FontSizes.PIE_LABEL}
        )

        if use_chinese:
            ax1.set_title(f'台灣 vs 外國跑者比例\n(總人數: {sum(sizes1):,})',
                         fontsize=FontSizes.TITLE, fontweight='bold')
        else:
            ax1.set_title(f'Taiwan vs Foreign Runners\n(Total: {sum(sizes1):,})',
                         fontsize=FontSizes.TITLE, fontweight='bold')

        # 右圖：外國跑者國籍分布
        ax2 = axes[1]

        top_n = 8
        if len(foreign_counts) > top_n:
            top_countries = foreign_counts.head(top_n).copy()
            other_count = foreign_counts.iloc[top_n:].sum()
            top_countries['Other'] = other_count
        else:
            top_countries = foreign_counts

        labels2 = []
        for code in top_countries.index:
            if code == 'Other':
                labels2.append('其他' if use_chinese else 'Other')
            else:
                labels2.append(COUNTRY_NAMES.get(code, code))

        sizes2 = top_countries.values
        colors2 = plt.cm.Set3(np.linspace(0, 1, len(sizes2)))

        ax2.pie(
            sizes2, labels=labels2, colors=colors2,
            autopct=lambda pct: f'{pct:.1f}%\n({int(pct/100*sum(sizes2)):,}人)' if pct > 3 else '',
            startangle=90, textprops={'fontsize': FontSizes.PIE_LABEL}
        )

        if use_chinese:
            ax2.set_title(f'外國跑者國籍分佈\n(外國跑者總數: {foreign_total:,})',
                         fontsize=FontSizes.TITLE, fontweight='bold')
        else:
            ax2.set_title(f'Foreign Runners by Nationality\n(Total Foreign: {foreign_total:,})',
                         fontsize=FontSizes.TITLE, fontweight='bold')

        plt.tight_layout()

        # 輸出國籍統計
        print("\n【國籍統計】")
        print(f"  台灣跑者: {tw_count:,} ({tw_count/len(df)*100:.1f}%)")
        print(f"  外國跑者: {foreign_total:,} ({foreign_total/len(df)*100:.1f}%)")
        print("\n  外國跑者國籍分佈:")
        for code, count in foreign_counts.head(10).items():
            name = COUNTRY_NAMES.get(code, code)
            pct = count / foreign_total * 100
            print(f"    {name} ({code}): {count:,} ({pct:.1f}%)")

        return self.save_chart(fig, context)
