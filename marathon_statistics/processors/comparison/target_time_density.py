"""
目標時間相對密度圖 (Target Time Relative Density Plot)
分析跑者相對於目標時間的分布情況
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from loguru import logger
from scipy import stats as scipy_stats

from ...constants import RACE_COLORS
from ...core.multi_race_context import MultiRaceContext
from .base_comparison import BaseComparisonProcessor


class TargetTimeDensityProcessor(BaseComparisonProcessor):
    """
    目標時間相對密度圖

    核密度估計圖 (KDE Plot)，雙線比較台北馬 vs. 渣打馬。
    僅納入完賽時間落在主要目標 (3:00, 3:30, 4:00, 4:30) 前後範圍內的跑者。
    X 軸計算： RelativeTime = 完賽時間 - 最近的目標時間
    範圍限制：僅顯示 -10 (分) 到 +5 (分) 的區間。
    """

    name = "TargetTimeDensity"
    description = "目標時間相對密度圖"
    filename = "target_time_density.png"

    # 主要目標時間（秒）
    TARGET_TIMES = [
        3 * 3600,       # 3:00:00
        3.5 * 3600,     # 3:30:00
        4 * 3600,       # 4:00:00
        4.5 * 3600,     # 4:30:00
    ]

    # 相對時間範圍（分鐘）
    RELATIVE_MIN = -10
    RELATIVE_MAX = 5

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """執行目標時間密度分析"""
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料才能進行比較")
            return context

        context.ensure_output_dirs()

        # 設置圖表樣式
        self.setup_chart_style(context)

        # 確保所有賽事都有 chip_time_seconds 欄位
        for race in context.races.values():
            self.ensure_chip_time_seconds(race)

        chart_path = self._generate_target_density(context)
        if chart_path:
            context.charts.append(chart_path)
            logger.info(f"已儲存: {chart_path}")

        return context

    def _calculate_relative_time(self, chip_time_seconds: float) -> float | None:
        """
        計算相對於最近目標時間的差值（分鐘）

        Returns:
            相對時間（分鐘），正值表示超過目標，負值表示未達目標
        """
        if chip_time_seconds is None or np.isnan(chip_time_seconds):
            return None

        # 找到最近的目標時間
        min_diff = float('inf')
        for target in self.TARGET_TIMES:
            diff = chip_time_seconds - target
            if abs(diff) < abs(min_diff):
                min_diff = diff

        # 轉換為分鐘
        relative_minutes = min_diff / 60

        # 只保留在範圍內的資料
        if self.RELATIVE_MIN <= relative_minutes <= self.RELATIVE_MAX:
            return relative_minutes
        return None

    def _generate_target_density(self, context: MultiRaceContext) -> Path | None:
        """生成目標時間相對密度圖"""
        races = list(context.races.values())
        if len(races) < 2:
            logger.warning("需要至少 2 個賽事資料")
            return None

        # 建立圖表
        fig, ax = plt.subplots(figsize=(14, 8))

        race_data = {}
        colors = [RACE_COLORS['taipei'], RACE_COLORS['standard']]
        x_range = np.linspace(self.RELATIVE_MIN, self.RELATIVE_MAX, 200)
        peak_info = []  # 儲存各賽事的波峰資訊

        for idx, race in enumerate(races[:2]):
            df = race.df.copy()

            # 計算相對時間
            relative_times = df['chip_time_seconds'].apply(self._calculate_relative_time)
            valid_times = relative_times.dropna().values

            if len(valid_times) < 10:
                logger.warning(f"{race.race_config.name} 有效資料不足")
                continue

            # 繪製 KDE
            kde = scipy_stats.gaussian_kde(valid_times)
            density = kde(x_range)

            # 找出波峰位置
            peak_idx = np.argmax(density)
            peak_x = x_range[peak_idx]
            peak_y = density[peak_idx]

            race_data[race.source_id] = {
                'name': race.race_config.name,
                'times': valid_times,
                'count': len(valid_times),
                'peak_x': peak_x,
                'median': float(np.median(valid_times)),
            }

            peak_info.append({
                'name': race.race_config.name,
                'peak_x': peak_x,
                'peak_y': peak_y,
                'color': colors[idx],
            })

            ax.plot(x_range, density, linewidth=2.5,
                   color=colors[idx], label=race.race_config.name)
            ax.fill_between(x_range, density, alpha=0.3, color=colors[idx])

        if len(race_data) < 2:
            logger.warning("有效資料不足以進行比較")
            plt.close(fig)
            return None

        # 添加波峰標記線和標註
        y_max = ax.get_ylim()[1]
        for info in peak_info:
            # 添加垂直虛線標記波峰位置
            ax.axvline(x=info['peak_x'], color=info['color'], linestyle=':',
                      linewidth=2, alpha=0.8)
            # 添加波峰位置標註
            ax.annotate(
                f"{info['name']}\n波峰: {info['peak_x']:+.1f}分",
                xy=(info['peak_x'], info['peak_y']),
                xytext=(info['peak_x'] + (1.5 if info == peak_info[0] else -1.5),
                        info['peak_y'] + y_max * 0.1),
                fontsize=10, fontweight='bold',
                color=info['color'],
                ha='center',
                arrowprops=dict(arrowstyle='->', color=info['color'], lw=1.5)
            )

        # 計算並顯示波峰差異（放在左下角，避免遮擋圖表）
        if len(peak_info) >= 2:
            peak_diff = peak_info[1]['peak_x'] - peak_info[0]['peak_x']
            diff_text = f"波峰差異: {abs(peak_diff):.1f} 分鐘"
            if peak_diff < 0:
                diff_text += f"\n({peak_info[1]['name']} 較早達標)"
            else:
                diff_text += f"\n({peak_info[0]['name']} 較早達標)"
            ax.text(0.02, 0.25, diff_text, transform=ax.transAxes,
                   fontsize=10, fontweight='bold',
                   ha='left', va='top',
                   bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.9, edgecolor='orange'))

        # 添加目標線（X = 0）
        ax.axvline(x=0, color='red', linestyle='--', linewidth=2, alpha=0.8,
                   label='目標時間')

        # 設定 X 軸
        ax.set_xlim(self.RELATIVE_MIN, self.RELATIVE_MAX)
        ax.set_xlabel('相對目標時間 (分鐘)', fontsize=12)

        # X 軸刻度
        x_ticks = np.arange(self.RELATIVE_MIN, self.RELATIVE_MAX + 1, 2)
        ax.set_xticks(x_ticks)
        ax.set_xticklabels([f'{int(t):+d}' for t in x_ticks], fontsize=11)

        # 設定 Y 軸
        ax.set_ylabel('密度', fontsize=12)

        # 標題
        target_labels = ['3:00', '3:30', '4:00', '4:30']
        ax.set_title(
            f'目標時間相對密度分布\n(目標: {", ".join(target_labels)})',
            fontsize=14, fontweight='bold'
        )

        # 添加說明（右上角）
        info_lines = [
            f"納入範圍: 目標時間 ±{abs(self.RELATIVE_MIN)}/{self.RELATIVE_MAX} 分鐘內的跑者"
        ]
        for rid, data in race_data.items():
            info_lines.append(f"{data['name']}: {data['count']:,} 人")
        ax.text(0.98, 0.98, '\n'.join(info_lines), transform=ax.transAxes,
               fontsize=10, verticalalignment='top', horizontalalignment='right',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        # 添加正負說明（圖表下方）
        ax.text(self.RELATIVE_MIN + 0.5, ax.get_ylim()[0] + (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.05,
               '← 達標 (負值)', fontsize=10, color='green', fontweight='bold')
        ax.text(self.RELATIVE_MAX - 0.5, ax.get_ylim()[0] + (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.05,
               '超時 (正值) →', fontsize=10, color='red', fontweight='bold',
               ha='right')

        # 圖例（左上角，在正負說明下方）
        ax.legend(loc='upper left', fontsize=10)

        plt.tight_layout()

        # 儲存圖表
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        # 儲存統計結果
        stats = {}
        for rid, data in race_data.items():
            times = data['times']
            stats[rid] = {
                'name': data['name'],
                'count': data['count'],
                'mean': float(np.mean(times)),
                'median': float(np.median(times)),
                'std': float(np.std(times)),
                'peak_position': data['peak_x'],
                'precision_rate': float(np.sum((times >= -1.5) & (times <= 0)) / len(times) * 100),
            }

        # 添加波峰差異資訊
        if len(peak_info) >= 2:
            stats['peak_comparison'] = {
                'peak_diff_minutes': peak_info[1]['peak_x'] - peak_info[0]['peak_x'],
                'earlier_race': peak_info[1]['name'] if peak_info[1]['peak_x'] < peak_info[0]['peak_x'] else peak_info[0]['name'],
            }

        context.set_comparison_result('target_time_density_stats', stats)

        return output_path
