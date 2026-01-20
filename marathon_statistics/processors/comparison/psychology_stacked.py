"""
壓線 vs. 安全區佔比圖 (Psychology Stacked Bar)
分析跑者的心理策略：精確壓線 vs. 安全緩衝
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

from ...constants import PSYCHOLOGY_COLORS, RACE_COLORS
from ...core.multi_race_context import MultiRaceContext
from .base_comparison import BaseComparisonProcessor


class PsychologyStackedProcessor(BaseComparisonProcessor):
    """
    壓線 vs. 安全區佔比圖

    堆疊長條圖或分組長條圖，基於 RelativeTime 分類：
    - 精確壓線 (Precision)： -1.5 分鐘 ≤ RelativeTime ≤ 0 分鐘
    - 安全緩衝 (Safety)： -6.0 分鐘 ≤ RelativeTime < -1.5 分鐘

    計算兩場賽事中，這兩類跑者在「成功達標群體」中的相對比例。
    """

    name = "PsychologyStacked"
    description = "壓線 vs. 安全區佔比圖"
    filename = "psychology_stacked.png"

    # 主要目標時間（秒）
    TARGET_TIMES = [
        3 * 3600,       # 3:00:00
        3.5 * 3600,     # 3:30:00
        4 * 3600,       # 4:00:00
        4.5 * 3600,     # 4:30:00
    ]

    # 心理策略定義（基於相對時間，分鐘）
    PSYCHOLOGY_CATEGORIES = [
        ('precision', '精確壓線', -1.5, 0),      # -1.5 ~ 0 分鐘
        ('safety', '安全緩衝', -6.0, -1.5),      # -6 ~ -1.5 分鐘
    ]

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """執行心理策略分析"""
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料才能進行比較")
            return context

        context.ensure_output_dirs()

        # 設置圖表樣式
        self.setup_chart_style(context)

        # 確保所有賽事都有 chip_time_seconds 欄位
        for race in context.races.values():
            self.ensure_chip_time_seconds(race)

        chart_path = self._generate_psychology_chart(context)
        if chart_path:
            context.charts.append(chart_path)
            logger.info(f"已儲存: {chart_path}")

        return context

    def _calculate_relative_time(self, chip_time_seconds: float) -> tuple[float | None, str | None]:
        """
        計算相對於最近目標時間的差值，並判斷是否達標

        Returns:
            (相對時間分鐘, 最近的目標時間標籤)
        """
        if chip_time_seconds is None or np.isnan(chip_time_seconds):
            return None, None

        # 找到最近的目標時間
        min_diff = float('inf')
        closest_target = None
        for target in self.TARGET_TIMES:
            diff = chip_time_seconds - target
            if abs(diff) < abs(min_diff):
                min_diff = diff
                closest_target = target

        relative_minutes = min_diff / 60

        # 轉換目標時間為標籤
        target_label = None
        if closest_target is not None:
            h = int(closest_target // 3600)
            m = int((closest_target % 3600) // 60)
            target_label = f"{h}:{m:02d}"

        return relative_minutes, target_label

    def _categorize_psychology(self, relative_minutes: float | None) -> str | None:
        """
        將相對時間分類為心理策略

        只分析達標的跑者（相對時間 <= 0）
        """
        if relative_minutes is None:
            return None

        for key, _, min_val, max_val in self.PSYCHOLOGY_CATEGORIES:
            if min_val <= relative_minutes <= max_val:
                return key

        return None

    def _generate_psychology_chart(self, context: MultiRaceContext) -> Path | None:
        """生成心理策略分析圖"""
        races = list(context.races.values())
        if len(races) < 2:
            logger.warning("需要至少 2 個賽事資料")
            return None

        race_stats = {}

        for race in races:
            df = race.df.copy()

            # 計算每位跑者的相對時間
            results = df['chip_time_seconds'].apply(self._calculate_relative_time)
            df['relative_time'] = [r[0] for r in results]
            df['target_label'] = [r[1] for r in results]

            # 只分析達標的跑者（相對時間 <= 0，即未超過目標）
            df['psychology'] = df['relative_time'].apply(self._categorize_psychology)

            # 統計各類別（只計算 precision 和 safety 區間內的跑者）
            valid_df = df[df['psychology'].notna()]
            total_achievers = len(valid_df)

            if total_achievers == 0:
                logger.warning(f"{race.race_config.name} 沒有達標跑者")
                continue

            category_counts = valid_df['psychology'].value_counts()

            stats = {}
            for key, label, _, _ in self.PSYCHOLOGY_CATEGORIES:
                count = category_counts.get(key, 0)
                pct = count / total_achievers * 100
                stats[key] = {'count': count, 'pct': pct, 'label': label}

            stats['total_achievers'] = total_achievers
            race_stats[race.source_id] = {
                'name': race.race_config.name,
                'stats': stats,
            }

        if len(race_stats) < 2:
            logger.warning("有效資料不足以進行比較")
            return None

        # 建立圖表 - 使用分組長條圖
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 7))

        race_ids = list(race_stats.keys())
        race_names = [race_stats[rid]['name'] for rid in race_ids]

        # 左圖：100% 堆疊長條圖
        x = np.arange(len(race_ids))
        width = 0.5
        bottom = np.zeros(len(race_ids))

        for key, label, _, _ in self.PSYCHOLOGY_CATEGORIES:
            values = [race_stats[rid]['stats'].get(key, {'pct': 0})['pct'] for rid in race_ids]
            bars = ax1.bar(x, values, width, label=label,
                          bottom=bottom, color=PSYCHOLOGY_COLORS[key],
                          edgecolor='black', alpha=0.85)

            # 添加百分比標籤
            for i, (bar, v) in enumerate(zip(bars, values)):
                if v >= 3:
                    ax1.text(bar.get_x() + bar.get_width() / 2,
                            bottom[i] + v / 2,
                            f'{v:.1f}%',
                            ha='center', va='center',
                            fontsize=12, fontweight='bold', color='white')

            bottom += values

        ax1.set_xticks(x)
        ax1.set_xticklabels(race_names, fontsize=11)
        ax1.set_ylabel('百分比 (%)', fontsize=12)
        ax1.set_ylim(0, 100)
        ax1.legend(loc='upper right', fontsize=10)
        ax1.set_title('達標跑者心理策略分布', fontsize=13, fontweight='bold')

        # 右圖：分組長條圖（絕對人數）
        x = np.arange(len(race_ids))
        width = 0.35

        for i, (key, label, _, _) in enumerate(self.PSYCHOLOGY_CATEGORIES):
            counts = [race_stats[rid]['stats'].get(key, {'count': 0})['count'] for rid in race_ids]
            offset = width * (i - 0.5)
            bars = ax2.bar(x + offset, counts, width, label=label,
                          color=PSYCHOLOGY_COLORS[key], edgecolor='black', alpha=0.85)

            # 添加人數標籤
            for bar, c in zip(bars, counts):
                ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 20,
                        f'{c:,}', ha='center', va='bottom', fontsize=10, fontweight='bold')

        ax2.set_xticks(x)
        ax2.set_xticklabels(race_names, fontsize=11)
        ax2.set_ylabel('人數', fontsize=12)
        ax2.legend(loc='upper right', fontsize=10)
        ax2.set_title('達標跑者心理策略人數', fontsize=13, fontweight='bold')

        # 添加說明
        explanation = (
            "分析範圍: 完賽時間在目標時間前 6 分鐘內的達標跑者\n"
            "精確壓線: 目標前 0~1.5 分鐘達標\n"
            "安全緩衝: 目標前 1.5~6 分鐘達標\n"
            f"目標時間: 3:00, 3:30, 4:00, 4:30"
        )
        fig.text(0.5, 0.02, explanation, ha='center', fontsize=10,
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        plt.tight_layout(rect=[0, 0.08, 1, 1])

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        # 儲存統計結果
        context.set_comparison_result('psychology_stacked_stats', race_stats)

        return output_path
