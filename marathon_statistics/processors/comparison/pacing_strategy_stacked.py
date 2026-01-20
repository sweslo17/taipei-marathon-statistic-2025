"""
配速策略分級堆疊圖 (Pacing Strategy Stacked Bar)
比較兩場賽事的配速策略分布
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from loguru import logger

from ...constants import PACING_COLORS
from ...core.multi_race_context import MultiRaceContext
from .base_comparison import BaseComparisonProcessor


class PacingStrategyStackedProcessor(BaseComparisonProcessor):
    """
    配速策略分級堆疊圖

    100% 堆疊長條圖，兩條 Bar 分別代表台北馬與渣打馬。
    依據 Ratio = 後半馬時間 / 前半馬時間 分類：
    - Negative Split (負分割)： Ratio < 1.0
    - Stable (穩健)： 1.0 ≤ Ratio < 1.1
    - Tired (疲勞)： 1.1 ≤ Ratio < 1.2
    - Bonk (撞牆)： Ratio ≥ 1.2
    """

    name = "PacingStrategyStacked"
    description = "配速策略分級堆疊圖"
    filename = "pacing_strategy_stacked.png"

    # 配速策略分類
    PACING_CATEGORIES = [
        ('negative_split', '負分割 (Negative Split)', lambda r: r < 1.0),
        ('stable', '穩健 (Stable)', lambda r: 1.0 <= r < 1.1),
        ('tired', '疲勞 (Tired)', lambda r: 1.1 <= r < 1.2),
        ('bonk', '撞牆 (Bonk)', lambda r: r >= 1.2),
    ]

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """執行配速策略分析"""
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料才能進行比較")
            return context

        context.ensure_output_dirs()

        # 設置圖表樣式
        self.setup_chart_style(context)

        # 確保所有賽事都有 chip_time_seconds 欄位
        for race in context.races.values():
            self.ensure_chip_time_seconds(race)

        chart_path = self._generate_pacing_stacked(context)
        if chart_path:
            context.charts.append(chart_path)
            logger.info(f"已儲存: {chart_path}")

        return context

    def _calculate_split_ratio(self, row: pd.Series) -> float | None:
        """
        計算分段比例 (後半馬時間 / 前半馬時間)

        嘗試從 raw_record.cp 中找到半程檢查點
        """
        try:
            raw_record = row.get('raw_record')
            if not raw_record or 'cp' not in raw_record:
                return None

            cp = raw_record['cp']
            chip_time = row.get('chip_time_seconds')
            if not chip_time or chip_time <= 0:
                return None

            # 尋找半程檢查點
            half_time = None

            # 優先找 21k 檢查點 (台北馬的半程點)
            for key in ['5', '21k']:
                if key in cp and cp[key].get('chip_time'):
                    half_time = cp[key]['chip_time']
                    break

            # 找 20k 檢查點 (渣打馬的接近半程點)
            if half_time is None:
                if '2' in cp and cp['2'].get('chip_time'):
                    # 渣打馬的 20k 檢查點
                    half_time = cp['2']['chip_time']

            if half_time is None or half_time <= 0:
                return None

            # 計算後半馬時間
            second_half = chip_time - half_time
            if second_half <= 0:
                return None

            # 計算比例
            ratio = second_half / half_time
            return ratio

        except (KeyError, TypeError, ValueError):
            return None

    def _categorize_pacing(self, ratio: float | None) -> str | None:
        """將配速比例分類"""
        if ratio is None:
            return None

        for key, _, condition in self.PACING_CATEGORIES:
            if condition(ratio):
                return key
        return None

    def _generate_pacing_stacked(self, context: MultiRaceContext) -> Path | None:
        """生成配速策略堆疊圖"""
        races = list(context.races.values())
        if len(races) < 2:
            logger.warning("需要至少 2 個賽事資料")
            return None

        race_stats = {}

        for race in races:
            df = race.df.copy()

            # 計算每位跑者的配速比例
            df['split_ratio'] = df.apply(self._calculate_split_ratio, axis=1)
            df['pacing_category'] = df['split_ratio'].apply(self._categorize_pacing)

            # 過濾有效資料
            valid_df = df[df['pacing_category'].notna()]

            if len(valid_df) == 0:
                logger.warning(f"{race.race_config.name} 沒有有效的配速資料")
                continue

            # 計算各類別人數
            category_counts = valid_df['pacing_category'].value_counts()

            stats = {}
            for key, label, _ in self.PACING_CATEGORIES:
                count = category_counts.get(key, 0)
                pct = count / len(valid_df) * 100
                stats[key] = {'count': count, 'pct': pct, 'label': label}

            stats['total'] = len(valid_df)
            race_stats[race.source_id] = {
                'name': race.race_config.name,
                'stats': stats,
            }

        if len(race_stats) < 2:
            logger.warning("有效的配速資料不足以進行比較")
            return None

        # 建立圖表
        fig, ax = plt.subplots(figsize=(12, 8))

        race_names = []
        race_ids = list(race_stats.keys())

        x = np.arange(len(race_ids))
        width = 0.5

        # 繪製堆疊長條圖
        bottom = np.zeros(len(race_ids))

        for key, label, _ in self.PACING_CATEGORIES:
            values = [race_stats[rid]['stats'].get(key, {'pct': 0})['pct'] for rid in race_ids]
            bars = ax.bar(x, values, width, label=label,
                         bottom=bottom, color=PACING_COLORS[key],
                         edgecolor='black', alpha=0.85)

            # 添加百分比標籤
            for i, (bar, v) in enumerate(zip(bars, values)):
                if v >= 3:  # 只顯示佔比 >= 3% 的標籤
                    ax.text(bar.get_x() + bar.get_width() / 2,
                           bottom[i] + v / 2,
                           f'{v:.1f}%',
                           ha='center', va='center',
                           fontsize=11, fontweight='bold',
                           color='black' if key in ['negative_split', 'stable'] else 'white')

            bottom += values

        # 設定 X 軸
        race_labels = [race_stats[rid]['name'] for rid in race_ids]
        ax.set_xticks(x)
        ax.set_xticklabels(race_labels, fontsize=12)

        # 設定 Y 軸
        ax.set_ylabel('百分比 (%)', fontsize=12)
        ax.set_ylim(0, 100)

        # 圖例
        ax.legend(loc='upper right', fontsize=11)

        # 標題
        ax.set_title('配速策略分布比較\n(Ratio = 後半馬時間 / 前半馬時間)',
                    fontsize=14, fontweight='bold')

        # 添加說明
        explanation = (
            "負分割 (Negative Split): Ratio < 1.0\n"
            "穩健 (Stable): 1.0 ≤ Ratio < 1.1\n"
            "疲勞 (Tired): 1.1 ≤ Ratio < 1.2\n"
            "撞牆 (Bonk): Ratio ≥ 1.2"
        )
        ax.text(0.02, 0.98, explanation, transform=ax.transAxes,
               fontsize=9, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        plt.tight_layout()

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        # 儲存統計結果
        context.set_comparison_result('pacing_strategy_stats', race_stats)

        return output_path
