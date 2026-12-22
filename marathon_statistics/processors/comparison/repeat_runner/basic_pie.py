"""
重複參賽者基礎圓餅圖
Basic Pie Charts for Repeat Runners (Gender and Age Distribution)
"""

from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
from loguru import logger

from ....constants import CHART_COLORS, AGE_GROUP_ORDER
from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from .base_repeat import BaseRepeatRunnerProcessor


class RepeatRunnerGenderPieProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者性別分布圓餅圖

    統計配對跑者的性別比例
    """

    name = "RepeatRunnerGenderPie"
    description = "重複參賽者性別分布圓餅圖"
    filename = "repeat_runner_gender_pie.png"

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成性別分布圓餅圖"""
        # 過濾有效資料（與其他圖表保持一致）
        valid_runners = self._filter_valid_runners(matched_runners)
        if not valid_runners:
            logger.warning("無有效配對跑者資料")
            return None

        # 統計性別分布
        gender_counts = Counter(r.gender for r in valid_runners)

        labels = []
        sizes = []
        colors = []

        # 依性別順序排列
        for gender in ['男', '女']:
            if gender in gender_counts:
                count = gender_counts[gender]
                labels.append(f"{gender} ({count}人)")
                sizes.append(count)
                colors.append(CHART_COLORS['male'] if gender == '男' else CHART_COLORS['female'])

        if not sizes:
            logger.warning("無性別資料可繪製")
            return None

        # 建立圖表
        fig, ax = plt.subplots(figsize=(8, 8))

        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            colors=colors,
            autopct='%1.1f%%',
            startangle=90,
            textprops={'fontsize': 12},
        )

        # 調整百分比文字樣式
        for autotext in autotexts:
            autotext.set_fontsize(14)
            autotext.set_fontweight('bold')

        ax.set_title(
            f'重複參賽者性別分布\n(共 {len(valid_runners)} 人)',
            fontsize=16,
            fontweight='bold',
        )

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return output_path


class RepeatRunnerAgePieProcessor(BaseRepeatRunnerProcessor):
    """
    重複參賽者年齡組別分布圓餅圖

    統計配對跑者的年齡組別分布
    """

    name = "RepeatRunnerAgePie"
    description = "重複參賽者年齡組別分布圓餅圖"
    filename = "repeat_runner_age_pie.png"

    # 年齡組顏色
    AGE_COLORS = [
        '#FF6B6B',  # 19歲以下
        '#4ECDC4',  # 20-29歲
        '#45B7D1',  # 30-39歲
        '#96CEB4',  # 40-49歲
        '#FFEAA7',  # 50-59歲
        '#DDA0DD',  # 60歲以上
    ]

    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """生成年齡組別分布圓餅圖"""
        # 過濾有效資料（與其他圖表保持一致）
        valid_runners = self._filter_valid_runners(matched_runners)
        if not valid_runners:
            logger.warning("無有效配對跑者資料")
            return None

        # 統計年齡組分布
        age_counts = Counter(r.age_group for r in valid_runners)

        # 依照 AGE_GROUP_ORDER 排序
        labels = []
        sizes = []
        colors = []

        # 簡化年齡組名稱對應
        age_mapping = {
            '19歲-': '19歲-',
            '20-29歲': '20-29歲',
            '30-39歲': '30-39歲',
            '40-49歲': '40-49歲',
            '50-59歲': '50-59歲',
            '60歲+': '60歲+',
        }

        for i, standard_name in enumerate(AGE_GROUP_ORDER[:6]):
            # 查找對應的計數
            count = 0
            for age_key, age_count in age_counts.items():
                if self._match_age_group(age_key, standard_name):
                    count += age_count

            if count > 0:
                labels.append(f"{standard_name} ({count}人)")
                sizes.append(count)
                colors.append(self.AGE_COLORS[i % len(self.AGE_COLORS)])

        if not sizes:
            logger.warning("無年齡組資料可繪製")
            return None

        # 建立圖表
        fig, ax = plt.subplots(figsize=(10, 8))

        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            colors=colors,
            autopct='%1.1f%%',
            startangle=90,
            textprops={'fontsize': 10},
        )

        # 調整百分比文字樣式
        for autotext in autotexts:
            autotext.set_fontsize(12)
            autotext.set_fontweight('bold')

        ax.set_title(
            f'重複參賽者年齡組別分布\n(共 {len(valid_runners)} 人)',
            fontsize=16,
            fontweight='bold',
        )

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        return output_path

    def _match_age_group(self, data_age: str, standard_age: str) -> bool:
        """比對年齡組是否相符"""
        # 簡化比對邏輯
        data_clean = data_age.replace(' ', '').replace('歳', '歲')
        standard_clean = standard_age.replace(' ', '')

        # 直接比對
        if data_clean == standard_clean:
            return True

        # 特殊處理 60歲以上
        if '60' in data_clean and '60' in standard_clean:
            return True

        # 處理範圍比對
        if '-' in data_clean and '-' in standard_clean:
            try:
                data_start = int(data_clean.split('-')[0])
                standard_start = int(standard_clean.split('-')[0])
                return data_start == standard_start
            except ValueError:
                pass

        return False
