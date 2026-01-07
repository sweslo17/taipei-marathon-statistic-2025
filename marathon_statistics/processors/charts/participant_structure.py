"""
參賽者結構分析處理器
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ...core.context import AnalysisContext
from ...constants import AGE_GROUP_ORDER
from ...utils.chart_utils import FontSizes
from .base_chart import BaseChartProcessor


class GenderAgeDistributionProcessor(BaseChartProcessor):
    """性別與年齡分布處理器"""

    name = "GenderAgeDistribution"
    description = "繪製性別與年齡分布圓餅圖"

    def process(self, context: AnalysisContext) -> AnalysisContext:
        # 生成兩張圖
        path1 = self._generate_gender_age_chart(context)
        if path1:
            context.charts.append(path1)
            print(f"已儲存: {path1}")

        path2 = self._generate_age_by_gender_chart(context)
        if path2:
            context.charts.append(path2)
            print(f"已儲存: {path2}")

        return context

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        return self._generate_gender_age_chart(context)

    def _generate_gender_age_chart(self, context: AnalysisContext) -> Path | None:
        """繪製性別與年齡分組參賽比例圓餅圖"""
        df = context.df
        use_chinese = context.use_chinese

        fig, axes = plt.subplots(1, 2, figsize=(14, 7))

        # 左圖：性別比例
        ax1 = axes[0]
        gender_counts = df['gender'].value_counts()

        labels1 = []
        sizes1 = []
        for gender in ['男', '女']:
            if gender in gender_counts.index:
                labels1.append(gender)
                sizes1.append(gender_counts[gender])

        colors1 = ['#4A90D9', '#E91E63']
        explode1 = (0.02, 0.02)

        ax1.pie(
            sizes1, explode=explode1, labels=labels1, colors=colors1,
            autopct=lambda pct: f'{pct:.1f}%\n({int(pct/100*sum(sizes1)):,}人)',
            startangle=90, textprops={'fontsize': FontSizes.PIE_LABEL, 'fontweight': 'bold'}
        )

        if use_chinese:
            ax1.set_title(f'性別比例\n(總人數: {sum(sizes1):,})', fontsize=FontSizes.TITLE, fontweight='bold')
        else:
            ax1.set_title(f'Gender Distribution\n(Total: {sum(sizes1):,})', fontsize=FontSizes.TITLE, fontweight='bold')

        # 右圖：年齡分組比例
        ax2 = axes[1]
        age_counts = df['age_group'].value_counts()

        labels2 = []
        sizes2 = []
        for age in AGE_GROUP_ORDER:
            if age in age_counts.index:
                labels2.append(age)
                sizes2.append(age_counts[age])

        other_count = len(df) - sum(sizes2)
        if other_count > 0:
            labels2.append('其他' if use_chinese else 'Other')
            sizes2.append(other_count)

        colors2 = plt.cm.Set3(np.linspace(0, 1, len(sizes2)))

        ax2.pie(
            sizes2, labels=labels2, colors=colors2,
            autopct=lambda pct: f'{pct:.1f}%\n({int(pct/100*sum(sizes2)):,}人)' if pct > 3 else '',
            startangle=90, textprops={'fontsize': FontSizes.PIE_LABEL}
        )

        if use_chinese:
            ax2.set_title(f'年齡分組比例\n(總人數: {sum(sizes2):,})', fontsize=FontSizes.TITLE, fontweight='bold')
        else:
            ax2.set_title(f'Age Group Distribution\n(Total: {sum(sizes2):,})', fontsize=FontSizes.TITLE, fontweight='bold')

        plt.tight_layout()

        # 儲存統計
        context.set_statistic('gender_distribution', dict(zip(labels1, sizes1)))
        context.set_statistic('age_distribution', dict(zip(labels2, sizes2)))

        # 輸出報告
        print("\n【參賽者性別與年齡分佈】")
        print("-" * 40)
        print("性別分佈:")
        for label, size in zip(labels1, sizes1):
            pct = size / sum(sizes1) * 100
            print(f"  {label}: {size:,} ({pct:.1f}%)")

        print("\n年齡分佈:")
        for label, size in zip(labels2, sizes2):
            pct = size / sum(sizes2) * 100
            print(f"  {label}: {size:,} ({pct:.1f}%)")

        self.filename = "gender_age_distribution.png"
        return self.save_chart(fig, context)

    def _generate_age_by_gender_chart(self, context: AnalysisContext) -> Path | None:
        """繪製分性別的年齡分組圓餅圖"""
        df = context.df
        use_chinese = context.use_chinese

        fig, axes = plt.subplots(1, 2, figsize=(14, 7))
        colors = plt.cm.Set2(np.linspace(0, 1, len(AGE_GROUP_ORDER) + 1))

        for idx, gender in enumerate(['男', '女']):
            ax = axes[idx]
            gender_df = df[df['gender'] == gender]
            age_counts = gender_df['age_group'].value_counts()

            labels = []
            sizes = []
            for age in AGE_GROUP_ORDER:
                if age in age_counts.index:
                    labels.append(age)
                    sizes.append(age_counts[age])

            other_count = len(gender_df) - sum(sizes)
            if other_count > 0:
                labels.append('其他' if use_chinese else 'Other')
                sizes.append(other_count)

            ax.pie(
                sizes, labels=labels, colors=colors[:len(sizes)],
                autopct=lambda pct: f'{pct:.1f}%\n({int(pct/100*sum(sizes)):,}人)' if pct > 3 else '',
                startangle=90, textprops={'fontsize': FontSizes.PIE_LABEL}
            )

            if use_chinese:
                gender_label = '男性' if gender == '男' else '女性'
                ax.set_title(f'{gender_label}年齡分佈\n(總人數: {len(gender_df):,})',
                            fontsize=FontSizes.TITLE, fontweight='bold')
            else:
                gender_en = 'Male' if gender == '男' else 'Female'
                ax.set_title(f'{gender_en} Age Distribution\n(Total: {len(gender_df):,})',
                            fontsize=FontSizes.TITLE, fontweight='bold')

        plt.tight_layout()

        # 輸出報告
        print("\n【分性別年齡分佈】")
        for gender in ['男', '女']:
            gender_df = df[df['gender'] == gender]
            age_counts = gender_df['age_group'].value_counts()
            gender_label = '男性' if gender == '男' else '女性'
            print(f"\n{gender_label} (n={len(gender_df):,}):")
            for age in AGE_GROUP_ORDER:
                if age in age_counts.index:
                    count = age_counts[age]
                    pct = count / len(gender_df) * 100
                    print(f"  {age}: {count:,} ({pct:.1f}%)")

        self.filename = "age_distribution_by_gender.png"
        return self.save_chart(fig, context)
