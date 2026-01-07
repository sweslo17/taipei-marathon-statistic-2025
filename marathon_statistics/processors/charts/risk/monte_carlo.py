"""
Monte Carlo 模擬圖表處理器
Monte Carlo Simulation Chart Processor
"""

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.ticker import FuncFormatter, MultipleLocator
from loguru import logger

from .base_risk_chart import BaseRiskChartProcessor
from ....core.context import AnalysisContext
from ....utils.simulation_utils import (
    run_monte_carlo_simulation,
    interpolate_trajectories,
    calculate_percentiles,
)


class MonteCarloProcessor(BaseRiskChartProcessor):
    """
    Task 3: Monte Carlo Simulation

    生成兩張圖表:
    - Fan Chart: 穩健型 vs 暴衝型跑者的完賽時間軌跡
    - Probability Density: 完賽時間機率密度分佈
    """

    name = "MonteCarlo"
    description = "Monte Carlo 模擬分析"
    filename = "task3a_fan_chart.png"

    def __init__(self, n_simulations: int = 5000, half_marathon_time: float = 7200):
        self.n_simulations = n_simulations
        self.half_marathon_time = half_marathon_time  # 預設 2:00:00

    def process(self, context: AnalysisContext) -> AnalysisContext:
        """覆寫 process 以產生兩張圖表"""
        chart_paths = self.generate_chart(context)
        if chart_paths:
            for path in chart_paths:
                if path:
                    context.charts.append(path)
                    print(f"已儲存: {path}")
        return context

    def generate_chart(self, context: AnalysisContext) -> list[Path] | None:
        logger.info(f"執行 Task 3: Monte Carlo Simulation (n={self.n_simulations})...")

        # 取得模擬種子資料
        seed_data = context.get_statistic('simulation_seeds')
        if seed_data is None:
            # 嘗試從資料計算種子
            seed_data = self._calculate_seed_data(context)
            if seed_data is None:
                logger.warning("無法取得模擬種子資料，跳過 Monte Carlo 模擬")
                return None
            context.set_statistic('simulation_seeds', seed_data)

        # 執行模擬
        sim_results = run_monte_carlo_simulation(
            seed_data,
            half_marathon_time_seconds=self.half_marathon_time,
            n_simulations=self.n_simulations
        )

        # 儲存模擬結果
        context.set_statistic('monte_carlo_results', {
            'stable_median': sim_results['stable']['median_finish'],
            'unstable_median': sim_results['unstable']['median_finish'],
            'n_simulations': self.n_simulations,
        })

        # 生成圖表
        fan_chart_path = self._generate_fan_chart(sim_results, context)
        density_chart_path = self._generate_density_chart(sim_results, context)

        logger.info(f"Task 3 圖表已儲存")
        return [fan_chart_path, density_chart_path]

    def _calculate_seed_data(self, context) -> dict | None:
        """從資料計算模擬種子"""
        df = context.df
        if df is None:
            return None

        required_cols = ['stability_rmse', 'half_marathon_time', 'second_half_time', 'is_dnf']
        if not all(col in df.columns for col in required_cols):
            return None

        # 過濾完賽者
        finishers = df[
            (~df['is_dnf']) &
            (df['stability_rmse'].notna()) &
            (df['half_marathon_time'].notna()) &
            (df['second_half_time'].notna()) &
            (df['half_marathon_time'] > 0)
        ].copy()

        if len(finishers) == 0:
            return None

        # 計算後半程比率
        finishers['second_half_ratio'] = finishers['second_half_time'] / finishers['half_marathon_time']

        # 取得穩定度分位數
        stability_quantiles = finishers['stability_rmse'].quantile([0.2, 0.8])

        # 穩健型: 前 20% (最低 RMSE)
        stable_mask = finishers['stability_rmse'] <= stability_quantiles[0.2]
        stable_runners = finishers[stable_mask]

        # 暴衝型: 後 20% (最高 RMSE)
        unstable_mask = finishers['stability_rmse'] >= stability_quantiles[0.8]
        unstable_runners = finishers[unstable_mask]

        return {
            'stable': {
                'name': '穩健型跑者',
                'count': len(stable_runners),
                'second_half_ratio_mean': float(stable_runners['second_half_ratio'].mean()),
                'second_half_ratio_std': float(stable_runners['second_half_ratio'].std()),
                'avg_stability_rmse': float(stable_runners['stability_rmse'].mean()),
            },
            'unstable': {
                'name': '暴衝型跑者',
                'count': len(unstable_runners),
                'second_half_ratio_mean': float(unstable_runners['second_half_ratio'].mean()),
                'second_half_ratio_std': float(unstable_runners['second_half_ratio'].std()),
                'avg_stability_rmse': float(unstable_runners['stability_rmse'].mean()),
            }
        }

    def _generate_fan_chart(self, sim_results: dict, context: AnalysisContext) -> Path:
        """生成扇形圖"""
        fig, ax = plt.subplots(figsize=(14, 9))

        half_time = sim_results['half_time']
        distances = np.linspace(21.097, 42.195, 50)

        # 內插軌跡
        stable_trajectories = interpolate_trajectories(
            half_time,
            sim_results['stable']['second_half_times'],
            distances
        )
        unstable_trajectories = interpolate_trajectories(
            half_time,
            sim_results['unstable']['second_half_times'],
            distances
        )

        # 計算百分位數
        stable_pct = calculate_percentiles(stable_trajectories)
        unstable_pct = calculate_percentiles(unstable_trajectories)

        # 理想軌跡（無掉速）
        ideal_times = [half_time + half_time * (d - 21.097) / (42.195 - 21.097) for d in distances]

        # 繪製理想線
        ax.plot(distances, np.array(ideal_times) / 60, '--', color='gray',
                linewidth=2, alpha=0.6, label='理想路徑 (無掉速)', zorder=1)

        # 繪製穩健型扇形
        ax.fill_between(distances, stable_pct['p2.5'] / 60, stable_pct['p97.5'] / 60,
                        alpha=0.2, color=self.COLORS['stable'], label='穩健型 95% CI', zorder=2)
        ax.fill_between(distances, stable_pct['p25'] / 60, stable_pct['p75'] / 60,
                        alpha=0.4, color=self.COLORS['stable'], label='穩健型 50% CI', zorder=3)
        ax.plot(distances, stable_pct['p50'] / 60, '-', color=self.COLORS['stable'],
                linewidth=3, label='穩健型中位數', zorder=4)

        # 繪製暴衝型扇形
        ax.fill_between(distances, unstable_pct['p2.5'] / 60, unstable_pct['p97.5'] / 60,
                        alpha=0.2, color=self.COLORS['unstable'], label='暴衝型 95% CI', zorder=2)
        ax.fill_between(distances, unstable_pct['p25'] / 60, unstable_pct['p75'] / 60,
                        alpha=0.4, color=self.COLORS['unstable'], label='暴衝型 50% CI', zorder=3)
        ax.plot(distances, unstable_pct['p50'] / 60, '-', color=self.COLORS['unstable'],
                linewidth=3, label='暴衝型中位數', zorder=4)

        # 關門時間線
        ax.axhline(y=330, color='darkred', linestyle='--', linewidth=2, alpha=0.7, zorder=5)
        ax.annotate('關門時間 5:30:00', xy=(23, 332), fontsize=12, color='darkred', fontweight='bold')

        # 起點標記
        ax.plot(21.097, half_time / 60, 'ko', markersize=12, zorder=6)
        ax.annotate('半馬完成\n2:00:00', xy=(21.097, half_time / 60),
                    xytext=(-50, 20), textcoords='offset points',
                    fontsize=11, ha='center',
                    arrowprops=dict(arrowstyle='->', color='black'))

        # 格式化
        def minutes_to_time(m, pos):
            hours = int(m // 60)
            mins = int(m % 60)
            return f'{hours}:{mins:02d}'

        ax.yaxis.set_major_formatter(FuncFormatter(minutes_to_time))
        ax.yaxis.set_major_locator(MultipleLocator(30))
        ax.yaxis.set_minor_locator(MultipleLocator(15))

        ax.set_xlabel('賽道距離 (km)', fontsize=14)
        ax.set_ylabel('累積時間', fontsize=14)
        ax.set_title('相同半馬成績，截然不同的命運\n(Same Half Split, Different Destinies)',
                     fontsize=18, fontweight='bold', pad=20)

        ax.set_xlim(21, 44.5)
        ax.set_ylim(120, 330)
        ax.legend(loc='upper left', fontsize=10)
        ax.grid(True, alpha=0.3, which='major')

        # 資訊框
        textstr = f'模擬次數: {self.n_simulations:,}\n起始半馬: 2:00:00'
        props = dict(boxstyle='round', facecolor='wheat', alpha=0.5)
        ax.text(0.98, 0.02, textstr, transform=ax.transAxes, fontsize=11,
                verticalalignment='bottom', horizontalalignment='right', bbox=props)

        plt.tight_layout()
        return self.save_chart(fig, context, 'task3a_fan_chart.png')

    def _generate_density_chart(self, sim_results: dict, context: AnalysisContext) -> Path:
        """生成機率密度圖"""
        fig, ax = plt.subplots(figsize=(12, 8))

        stable_finish_min = sim_results['stable']['finish_times'] / 60
        unstable_finish_min = sim_results['unstable']['finish_times'] / 60

        # KDE 曲線
        sns.kdeplot(stable_finish_min, ax=ax, color=self.COLORS['stable'],
                    linewidth=3, label='穩健型跑者', fill=True, alpha=0.3)
        sns.kdeplot(unstable_finish_min, ax=ax, color=self.COLORS['unstable'],
                    linewidth=3, label='暴衝型跑者', fill=True, alpha=0.3)

        # 關門時間線
        ax.axvline(x=330, color='darkred', linestyle='--', linewidth=2)
        ax.annotate('關門時間\n5:30:00', xy=(330, ax.get_ylim()[1] * 0.8),
                    fontsize=12, color='darkred', fontweight='bold', ha='left')

        # 中位數線
        stable_median = np.median(stable_finish_min)
        unstable_median = np.median(unstable_finish_min)
        ax.axvline(x=stable_median, color=self.COLORS['stable'], linestyle=':', linewidth=2)
        ax.axvline(x=unstable_median, color=self.COLORS['unstable'], linestyle=':', linewidth=2)

        # 格式化
        def minutes_to_time(m, pos):
            hours = int(m // 60)
            mins = int(m % 60)
            return f'{hours}:{mins:02d}'

        ax.xaxis.set_major_formatter(FuncFormatter(minutes_to_time))
        ax.xaxis.set_major_locator(MultipleLocator(30))

        ax.set_xlabel('預估完賽時間', fontsize=14)
        ax.set_ylabel('機率密度', fontsize=14)
        ax.set_title('完賽時間機率密度分佈\n(Finish Time Probability Density)',
                     fontsize=18, fontweight='bold', pad=20)
        ax.legend(fontsize=12)
        ax.grid(True, alpha=0.3)

        # 統計資訊框
        stats_text = (
            f"穩健型: 中位數 {minutes_to_time(stable_median, 0)}\n"
            f"暴衝型: 中位數 {minutes_to_time(unstable_median, 0)}\n"
            f"時間差距: {unstable_median - stable_median:.1f} 分鐘"
        )
        props = dict(boxstyle='round', facecolor='wheat', alpha=0.5)
        ax.text(0.98, 0.98, stats_text, transform=ax.transAxes, fontsize=11,
                verticalalignment='top', horizontalalignment='right', bbox=props)

        plt.tight_layout()
        return self.save_chart(fig, context, 'task3b_probability_density.png')
