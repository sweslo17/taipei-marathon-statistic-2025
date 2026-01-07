"""
目標時間聚集效應分析處理器（Pacer Effect / 跟車效應）
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from ...core.context import AnalysisContext
from ...utils.time_utils import minutes_to_hmm
from ...utils.chart_utils import FontSizes
from .base_chart import BaseChartProcessor


class PacingEffectProcessor(BaseChartProcessor):
    """
    目標時間聚集效應分析處理器

    Pacer Effect（配速員效應/跟車效應）解釋：
    - 馬拉松跑者通常會設定整數時間目標（如 Sub 3、Sub 4）
    - 配速員（Pacer）會帶領跑者以特定配速前進，目標是剛好跑進目標時間內
    - 因此，在目標時間「前」會有大量跑者完賽（剛好達標）
    - 目標時間「後」人數會驟降（未達標者通常會差距較大）
    - 這種「目標時間前聚集、目標時間後驟降」的現象稱為 Pacer Effect
    """

    name = "PacingEffect"
    description = "分析目標時間聚集效應（跟車效應）"
    filename = "pacing_effect.png"

    # 圖表檔名
    distribution_filename = "pacing_effect_distribution.png"  # 完賽時間分布
    comparison_filename = "pacing_effect_comparison.png"      # 人數對比與差值
    beeswarm_filename = "pacing_effect_beeswarm.png"          # Beeswarm Plot

    # 常見的目標時間（分鐘）- 只保留主要目標時間
    TARGET_TIMES = {
        'Sub 3:00': 180,
        'Sub 3:30': 210,
        'Sub 4:00': 240,
        'Sub 4:30': 270,
        'Sub 5:00': 300,
        'Sub 5:30': 330,
    }

    # 擴展目標時間（包含 15 分鐘間隔）
    ALL_TARGET_TIMES = {
        'Sub 2:30': 150,
        'Sub 2:45': 165,
        'Sub 3:00': 180,
        'Sub 3:15': 195,
        'Sub 3:30': 210,
        'Sub 3:45': 225,
        'Sub 4:00': 240,
        'Sub 4:15': 255,
        'Sub 4:30': 270,
        'Sub 4:45': 285,
        'Sub 5:00': 300,
        'Sub 5:15': 315,
        'Sub 5:30': 330,
    }

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        df = context.df
        config = context.race_config
        use_chinese = context.use_chinese

        times_minutes = df['chip_time_seconds'] / 60
        time_min = config.time_min_minutes
        time_max = config.time_max_minutes

        # 用 1 分鐘為區間統計
        bins = np.arange(time_min, time_max + 1, 1)
        counts, _ = np.histogram(times_minutes, bins=bins)

        # 分析聚集效應（使用 1 分鐘窗口）
        pacing_effects = self._analyze_pacing_effects(counts, time_min, time_max)
        context.set_statistic('pacing_effect', pacing_effects)

        # 圖表 1：完賽時間分布
        distribution_path = self._generate_distribution_chart(
            counts, bins, time_min, time_max, pacing_effects, context
        )

        # 圖表 2：人數對比與差值
        comparison_path = self._generate_comparison_chart(
            pacing_effects, context
        )

        # 圖表 3：Beeswarm Plot
        beeswarm_path = self._generate_beeswarm_chart(
            context.df, pacing_effects, context
        )

        # 輸出報告
        self._print_report(pacing_effects, use_chinese)

        return distribution_path

    def _generate_distribution_chart(
        self, counts: np.ndarray, bins: np.ndarray,
        time_min: int, time_max: int,
        pacing_effects: list, context: AnalysisContext
    ) -> Path:
        """圖表 1：完賽時間分布（1分鐘區間）"""
        use_chinese = context.use_chinese

        fig, ax = plt.subplots(figsize=(14, 6))
        x = bins[:-1]

        # 繪製直方圖
        ax.bar(x, counts, width=1, alpha=0.7, color='steelblue', edgecolor='none')

        # 計算並繪製移動平均
        window_size = 5
        baseline = np.convolve(counts, np.ones(window_size)/window_size, mode='same')
        ax.plot(x, baseline, color='red', linewidth=2, linestyle='--',
                label='移動平均 (5分鐘)' if use_chinese else 'Moving Avg (5min)')

        # 標記主要目標時間，並用不同顏色顯示聚集程度
        for target_name, target_min in self.TARGET_TIMES.items():
            if time_min <= target_min <= time_max:
                effect = next((e for e in pacing_effects if e['target_minutes'] == target_min), None)
                if effect and effect['effect_ratio'] > 1.5:
                    color = '#E91E63'  # 粉紅色 - 聚集效應強
                elif effect and effect['effect_ratio'] > 1.2:
                    color = '#FF9800'  # 橘色 - 聚集效應中等
                else:
                    color = '#4CAF50'  # 綠色 - 聚集效應弱

                ax.axvline(target_min, color=color, linestyle='-', alpha=0.8, linewidth=2)
                time_str = minutes_to_hmm(target_min)
                ax.annotate(time_str, xy=(target_min, ax.get_ylim()[1]*0.95),
                           fontsize=FontSizes.ANNOTATION, ha='center',
                           color=color, fontweight='bold')

        if use_chinese:
            ax.set_xlabel('完賽時間 (分鐘)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('人數', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title('完賽時間分布 (1分鐘區間) - Pacer Effect 分析\n'
                         '垂直線顏色: 粉紅=強聚集(>1.5x) | 橘色=中等(>1.2x) | 綠色=弱',
                         fontsize=FontSizes.TITLE, fontweight='bold')
        else:
            ax.set_xlabel('Finish Time (minutes)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('Count', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title('Finish Time Distribution (1-min bins) - Pacer Effect Analysis',
                         fontsize=FontSizes.TITLE, fontweight='bold')

        tick_positions = np.arange(time_min, time_max + 1, 30)
        tick_labels = [minutes_to_hmm(t) for t in tick_positions]
        ax.set_xticks(tick_positions)
        ax.set_xticklabels(tick_labels, fontsize=FontSizes.TICK_LABEL)
        ax.set_xlim(time_min, time_max)
        ax.legend(fontsize=FontSizes.LEGEND)
        ax.grid(axis='y', alpha=0.3)
        ax.tick_params(axis='y', labelsize=FontSizes.TICK_LABEL)

        plt.tight_layout()

        # 儲存圖表
        output_path = context.chart_dir / self.distribution_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)
        print(f"  圖表已儲存: {output_path}")
        return output_path

    def _generate_comparison_chart(
        self, pacing_effects: list, context: AnalysisContext
    ) -> Path:
        """圖表 2：人數對比（上）與人數差（下）"""
        use_chinese = context.use_chinese

        valid_effects = [e for e in pacing_effects if e['total_near_target'] > 30]
        valid_effects.sort(key=lambda x: x['target_minutes'])

        if not valid_effects:
            return None

        fig, axes = plt.subplots(2, 1, figsize=(14, 10))

        targets = [e['target'] for e in valid_effects]
        pre_counts = [e['pre_count'] for e in valid_effects]
        post_counts = [e['post_count'] for e in valid_effects]
        ratios = [e['effect_ratio'] for e in valid_effects]
        diffs = [e['pre_count'] - e['post_count'] for e in valid_effects]

        x_pos = np.arange(len(targets))

        # ===== 上圖：人數對比（柱狀圖 + 比值標註）=====
        ax1 = axes[0]
        width = 0.35

        ax1.bar(x_pos - width/2, pre_counts, width,
               label='目標前1分鐘' if use_chinese else 'Pre-target 1min',
               color='#4CAF50', alpha=0.8)
        ax1.bar(x_pos + width/2, post_counts, width,
               label='目標後1分鐘' if use_chinese else 'Post-target 1min',
               color='#FF9800', alpha=0.8)

        # 標記比值
        for i, (pre, post, ratio) in enumerate(zip(pre_counts, post_counts, ratios)):
            max_val = max(pre, post)
            if ratio > 2.0:
                color = '#D32F2F'
                marker = '★★'
            elif ratio > 1.5:
                color = '#E91E63'
                marker = '★'
            elif ratio > 1.2:
                color = '#FF9800'
                marker = ''
            elif ratio < 0.8:
                color = '#2196F3'
                marker = '↓'
            else:
                color = 'gray'
                marker = ''

            ax1.annotate(f'{marker}{ratio:.2f}x',
                        xy=(x_pos[i], max_val + 5),
                        fontsize=FontSizes.ANNOTATION - 1,
                        ha='center', fontweight='bold', color=color)

        ax1.set_xticks(x_pos)
        ax1.set_xticklabels(targets, rotation=45, ha='right', fontsize=FontSizes.TICK_LABEL)

        if use_chinese:
            ax1.set_xlabel('目標時間', fontsize=FontSizes.AXIS_LABEL)
            ax1.set_ylabel('人數', fontsize=FontSizes.AXIS_LABEL)
            ax1.set_title('Pacer Effect：目標時間前後 1 分鐘人數對比\n'
                         '(★★ >2x | ★ >1.5x | ↓ <0.8x 反向)',
                         fontsize=FontSizes.SUBTITLE, fontweight='bold')
        else:
            ax1.set_xlabel('Target Time', fontsize=FontSizes.AXIS_LABEL)
            ax1.set_ylabel('Count', fontsize=FontSizes.AXIS_LABEL)
            ax1.set_title('Pacer Effect: 1-min Pre vs Post Target Comparison',
                         fontsize=FontSizes.SUBTITLE, fontweight='bold')

        ax1.legend(fontsize=FontSizes.LEGEND)
        ax1.grid(axis='y', alpha=0.3)
        ax1.tick_params(axis='y', labelsize=FontSizes.TICK_LABEL)

        # ===== 下圖：人數差（正值=聚集效應，負值=反向效應）=====
        ax2 = axes[1]

        # 根據正負值設定顏色
        colors = ['#4CAF50' if d >= 0 else '#2196F3' for d in diffs]

        bars = ax2.bar(x_pos, diffs, color=colors, alpha=0.8, edgecolor='none')

        # 標記人數差
        for i, diff in enumerate(diffs):
            va = 'bottom' if diff >= 0 else 'top'
            offset = 2 if diff >= 0 else -2
            ax2.annotate(f'{diff:+d}',
                        xy=(x_pos[i], diff + offset),
                        fontsize=FontSizes.ANNOTATION - 1,
                        ha='center', va=va, fontweight='bold',
                        color=colors[i])

        # 繪製零線
        ax2.axhline(0, color='red', linestyle='--', linewidth=1.5)

        ax2.set_xticks(x_pos)
        ax2.set_xticklabels(targets, rotation=45, ha='right', fontsize=FontSizes.TICK_LABEL)

        if use_chinese:
            ax2.set_xlabel('目標時間', fontsize=FontSizes.AXIS_LABEL)
            ax2.set_ylabel('人數差 (目標前 - 目標後)', fontsize=FontSizes.AXIS_LABEL)
            ax2.set_title('Pacer Effect：目標時間前後 1 分鐘人數差\n'
                         '(綠色=正向聚集 | 藍色=反向效應)',
                         fontsize=FontSizes.SUBTITLE, fontweight='bold')
        else:
            ax2.set_xlabel('Target Time', fontsize=FontSizes.AXIS_LABEL)
            ax2.set_ylabel('Count Difference (Pre - Post)', fontsize=FontSizes.AXIS_LABEL)
            ax2.set_title('Pacer Effect: 1-min Count Difference',
                         fontsize=FontSizes.SUBTITLE, fontweight='bold')

        ax2.grid(axis='y', alpha=0.3)
        ax2.tick_params(axis='y', labelsize=FontSizes.TICK_LABEL)

        plt.tight_layout()

        # 儲存圖表
        output_path = context.chart_dir / self.comparison_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)
        print(f"  圖表已儲存: {output_path}")
        return output_path

    def _generate_beeswarm_chart(
        self, df: pd.DataFrame,
        pacing_effects: list, context: AnalysisContext
    ) -> Path | None:
        """
        生成 Beeswarm Plot：顯示各目標時間周圍的跑者分布

        Beeswarm Plot 的優點：
        - 每個點代表一位跑者，可直觀看到個體分布
        - 聚集處會自然形成「蜂群」效果
        - 可以清楚看到目標時間前後的密度差異
        """
        use_chinese = context.use_chinese

        # 選取主要目標時間
        valid_effects = [e for e in pacing_effects
                        if e['total_near_target'] > 50
                        and e['target_minutes'] in self.TARGET_TIMES.values()]
        valid_effects.sort(key=lambda x: x['target_minutes'])

        if len(valid_effects) < 3:
            return None

        # 準備繪圖資料：每個目標時間前後各 3 分鐘的跑者
        window = 3  # 前後各 3 分鐘（避免資料量太大）
        plot_data = []

        times_minutes = df['chip_time_seconds'] / 60

        for effect in valid_effects:
            target_min = effect['target_minutes']
            target_name = effect['target']

            # 篩選在目標時間前後 window 分鐘內的跑者
            mask = (times_minutes >= target_min - window) & (times_minutes < target_min + window)
            runners_near_target = times_minutes[mask]

            for time_val in runners_near_target:
                offset = time_val - target_min  # 與目標時間的差距
                plot_data.append({
                    'target': target_name,
                    'offset': offset,
                    'position': 'before' if offset < 0 else 'after'
                })

        if not plot_data:
            return None

        plot_df = pd.DataFrame(plot_data)

        # 建立圖表（橫向：X軸為時間差距，Y軸為目標時間）
        fig, ax = plt.subplots(figsize=(14, 8))

        # 設定配色：目標前（綠色）vs 目標後（橘色）
        palette = {'before': '#4CAF50', 'after': '#FF9800'}

        # 繪製 Beeswarm Plot（X/Y 對調）
        sns.swarmplot(
            data=plot_df,
            x='offset',
            y='target',
            hue='position',
            palette=palette,
            size=3,
            alpha=0.6,
            ax=ax
        )

        # 標記目標時間線（x=0）
        ax.axvline(0, color='red', linestyle='--', linewidth=2.5, label='目標時間' if use_chinese else 'Target Time')

        # 為每個目標時間標註人數統計（放在右側）
        for i, effect in enumerate(valid_effects):
            ratio = effect['effect_ratio']
            pre = effect['pre_count']
            post = effect['post_count']

            # 標註比值
            if ratio > 2.0:
                color = '#D32F2F'
                marker = '★★'
            elif ratio > 1.5:
                color = '#E91E63'
                marker = '★'
            elif ratio < 0.8:
                color = '#2196F3'
                marker = '↓'
            else:
                color = 'gray'
                marker = ''

            ax.annotate(
                f'{marker}{ratio:.2f}x ({pre}/{post})',
                xy=(window + 0.2, i),
                ha='left', va='center',
                fontsize=FontSizes.ANNOTATION,
                fontweight='bold',
                color=color
            )

        # 設定軸標籤和標題
        ax.set_xlim(-window - 0.5, window + 2.0)
        ax.set_xlabel('與目標時間的差距（分鐘）\n← 目標前（達標） | 目標後（未達標）→' if use_chinese
                     else 'Minutes from Target\n← Before (Made it) | After (Missed) →',
                     fontsize=FontSizes.AXIS_LABEL)
        ax.set_ylabel('目標時間' if use_chinese else 'Target Time',
                     fontsize=FontSizes.AXIS_LABEL)

        if use_chinese:
            ax.set_title(
                'Pacer Effect Beeswarm Plot：各目標時間前後跑者分布\n'
                '(每點=1位跑者 | 紅線=目標時間 | 綠色=達標 | 橘色=未達標)',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )
        else:
            ax.set_title(
                'Pacer Effect Beeswarm Plot: Runner Distribution Around Target Times',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )

        # 更新圖例
        handles, labels = ax.get_legend_handles_labels()
        new_labels = []
        for label in labels:
            if label == 'before':
                new_labels.append('達標 (目標前)' if use_chinese else 'Made it (Before)')
            elif label == 'after':
                new_labels.append('未達標 (目標後)' if use_chinese else 'Missed (After)')
            else:
                new_labels.append(label)
        ax.legend(handles, new_labels, fontsize=FontSizes.LEGEND, loc='upper left')

        ax.tick_params(axis='both', labelsize=FontSizes.TICK_LABEL)
        ax.grid(axis='x', alpha=0.3)

        plt.tight_layout()

        # 儲存圖表
        output_path = context.chart_dir / self.beeswarm_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)

        print(f"  圖表已儲存: {output_path}")
        return output_path

    def _analyze_pacing_effects(self, counts: np.ndarray, time_min: int, time_max: int) -> list:
        """
        分析各目標時間的聚集效應（使用 1 分鐘窗口）

        聚集效應計算方式：
        - pre_count: 目標時間「前」1 分鐘的完賽人數（如 Sub 3:00 則計算 2:59 的人數）
        - post_count: 目標時間「後」1 分鐘的完賽人數（如 Sub 3:00 則計算 3:00 的人數）
        - effect_ratio: pre_count / post_count
        - 比值 > 1 表示目標前人數較多（Pacer Effect 存在）
        - 比值越高，表示 Pacer Effect 越明顯
        """
        pacing_effects = []

        for target_name, target_min in self.ALL_TARGET_TIMES.items():
            if target_min < time_min or target_min > time_max:
                continue

            idx = target_min - time_min

            # 目標時間前 1 分鐘（例：Sub 3:00 → 2:59 那一分鐘）
            pre_idx = idx - 1
            pre_count = int(counts[pre_idx]) if 0 <= pre_idx < len(counts) else 0

            # 目標時間後 1 分鐘（例：Sub 3:00 → 3:00 那一分鐘）
            post_idx = idx
            post_count = int(counts[post_idx]) if 0 <= post_idx < len(counts) else 0

            # 計算效應比值
            if post_count > 0:
                effect_ratio = pre_count / post_count
            else:
                effect_ratio = float('inf') if pre_count > 0 else 1.0

            # 計算前後 5 分鐘的總人數（用於過濾資料太少的目標）
            pre_5min_start = max(0, idx - 5)
            pre_5min_count = int(counts[pre_5min_start:idx].sum())
            post_5min_end = min(len(counts), idx + 5)
            post_5min_count = int(counts[idx:post_5min_end].sum())

            pacing_effects.append({
                'target': target_name,
                'target_minutes': target_min,
                'pre_count': pre_count,      # 目標前 1 分鐘人數
                'post_count': post_count,    # 目標後 1 分鐘人數
                'effect_ratio': effect_ratio,
                'total_near_target': pre_count + post_count,  # 前後 1 分鐘總人數
                'pre_5min_count': pre_5min_count,   # 目標前 5 分鐘總人數
                'post_5min_count': post_5min_count, # 目標後 5 分鐘總人數
            })

        pacing_effects.sort(key=lambda x: x['effect_ratio'], reverse=True)
        return pacing_effects

    def _print_report(self, pacing_effects: list, use_chinese: bool) -> None:
        """輸出分析報告"""
        print("\n" + "="*70)
        print("【Pacer Effect（配速員效應/跟車效應）分析】" if use_chinese else "[Pacer Effect Analysis]")
        print("="*70)

        print("\n📌 什麼是 Pacer Effect？")
        print("-" * 50)
        print("馬拉松跑者通常會設定整數時間目標（如 Sub 3、Sub 4）。")
        print("配速員（Pacer）會帶領跑者以特定配速前進。")
        print("因此在目標時間「前」1分鐘會有較多跑者完賽，")
        print("目標時間「後」1分鐘人數會明顯下降。")
        print("")
        print("📊 統計方式：目標前1分鐘人數 ÷ 目標後1分鐘人數")
        print("   ★★ 比值 > 2.0：非常強烈的 Pacer Effect")
        print("   ★  比值 > 1.5：明顯的 Pacer Effect")
        print("   ◆  比值 < 0.8：反向效應（目標後人數較多）\n")

        print(f"{'目標時間':<12} {'前1分鐘':>10} {'後1分鐘':>10} {'比值':>8} {'效應':<6}")
        print("-" * 52)

        sorted_effects = sorted(pacing_effects, key=lambda x: x['target_minutes'])
        for e in sorted_effects:
            if e['total_near_target'] > 20:
                ratio_str = f"{e['effect_ratio']:.2f}" if e['effect_ratio'] < 100 else "∞"
                if e['effect_ratio'] > 2.0:
                    marker = "★★"
                elif e['effect_ratio'] > 1.5:
                    marker = "★"
                elif e['effect_ratio'] < 0.8:
                    marker = "◆"
                else:
                    marker = ""
                print(f"{e['target']:<12} {e['pre_count']:>10,} {e['post_count']:>10,} {ratio_str:>8}x {marker}")

        # 顯示最明顯的聚集效應
        print("\n🏆 最明顯的 Pacer Effect（前 5 名）")
        print("-" * 50)
        top_effects = [e for e in pacing_effects if e['total_near_target'] > 30][:5]
        for i, e in enumerate(top_effects, 1):
            ratio_str = f"{e['effect_ratio']:.2f}" if e['effect_ratio'] < 100 else "∞"
            print(f"  {i}. {e['target']}: 比值 {ratio_str}x "
                  f"(前:{e['pre_count']:,} / 後:{e['post_count']:,})")

        # 顯示反向效應
        reverse_effects = [e for e in pacing_effects
                         if e['effect_ratio'] < 0.8 and e['total_near_target'] > 30]
        if reverse_effects:
            print("\n⚠️ 反向效應（目標後人數反而較多）")
            print("-" * 50)
            for e in sorted(reverse_effects, key=lambda x: x['effect_ratio']):
                ratio_str = f"{e['effect_ratio']:.2f}"
                print(f"  {e['target']}: 比值 {ratio_str}x "
                      f"(前:{e['pre_count']:,} / 後:{e['post_count']:,})")
