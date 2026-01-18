"""
十大跑團箱型圖 Processor
"""

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

from ...core.context import AnalysisContext
from ...utils.time_utils import seconds_to_time_str
from .base_chart import BaseChartProcessor


class TopTeamsBoxplotProcessor(BaseChartProcessor):
    """
    十大跑團內部分佈圖

    挑選人數最多的前 10 大跑團，並排畫出箱型圖
    揭露大團內部真相——是靠幾個神人拉高平均，還是全員皆兵
    """

    name = "TopTeamsBoxplot"
    description = "十大跑團箱型圖"
    filename = "top_teams_boxplot.png"

    TOP_N = 10  # 前幾大跑團

    def should_run(self, context: AnalysisContext) -> bool:
        """檢查是否有跑團資料"""
        if context.df is None:
            return False
        return "team" in context.df.columns and context.df["team"].notna().any()

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        if not self.should_run(context):
            print("  跳過：無跑團資料")
            return None

        df = context.df

        # 找出前 N 大跑團
        team_counts = (
            df[df["team"].notna()]
            .groupby("team")
            .size()
            .sort_values(ascending=False)
        )

        top_teams = team_counts.head(self.TOP_N).index.tolist()

        if len(top_teams) == 0:
            print("  跳過：無跑團資料")
            return None

        # 準備箱型圖資料（使用秒數）
        boxplot_data = []
        labels = []
        for team in top_teams:
            team_df = df[df["team"] == team]
            times_seconds = team_df["chip_time_seconds"]
            boxplot_data.append(times_seconds.values)
            count = len(team_df)
            mean_time = seconds_to_time_str(team_df["chip_time_seconds"].mean(), short=True)
            labels.append(f"{team}\n(n={count}, avg={mean_time})")

        # 繪製圖表
        fig, ax = plt.subplots(figsize=(16, 9))

        bp = ax.boxplot(
            boxplot_data,
            labels=labels,
            patch_artist=True,
            showmeans=True,
            meanprops=dict(marker="D", markerfacecolor="red", markersize=8),
        )

        # 設定顏色
        colors = plt.cm.Set3(np.linspace(0, 1, len(boxplot_data)))
        for patch, color in zip(bp["boxes"], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)

        # 加入全體平均線
        overall_mean = df["chip_time_seconds"].mean()
        ax.axhline(
            y=overall_mean,
            color="red",
            linestyle="--",
            alpha=0.7,
            label=f"全體平均 ({seconds_to_time_str(overall_mean, short=True)})",
        )

        # 標籤
        ax.set_xlabel("跑團", fontsize=16)
        ax.set_ylabel("完賽時間", fontsize=16)
        ax.set_title(
            f"前 {self.TOP_N} 大跑團完賽時間分佈",
            fontsize=18,
            fontweight="bold",
        )

        # Y 軸格式化為 時:分
        def format_time(x, pos):
            return seconds_to_time_str(x, short=True)

        ax.yaxis.set_major_formatter(mticker.FuncFormatter(format_time))
        ax.tick_params(axis='y', labelsize=13)

        # 旋轉 X 軸標籤
        plt.xticks(rotation=45, ha="right", fontsize=12)

        # 格線
        ax.grid(True, alpha=0.3, axis="y")
        ax.legend(loc="upper right", fontsize=13)

        # Y 軸範圍
        y_min = min([min(d) for d in boxplot_data]) - 600  # 減 10 分鐘
        y_max = max([max(d) for d in boxplot_data]) + 600  # 加 10 分鐘
        ax.set_ylim(y_min, y_max)

        # 加入說明
        ax.text(
            0.02,
            0.98,
            "紅色菱形 = 平均值\n橫線 = 中位數\n箱子 = Q1-Q3",
            transform=ax.transAxes,
            fontsize=12,
            verticalalignment="top",
            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
        )

        plt.tight_layout()
        return self.save_chart(fig, context)
