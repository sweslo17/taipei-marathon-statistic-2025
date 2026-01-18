"""
跑團實力象限圖 Processor
"""

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

from ...core.context import AnalysisContext
from ...utils.time_utils import seconds_to_time_str
from .base_chart import BaseChartProcessor


class TeamQuadrantProcessor(BaseChartProcessor):
    """
    跑團實力象限圖

    X 軸 = 跑團人數
    Y 軸 = 平均完賽時間（時:分）
    圓點大小 = 標準差的倒數（越小代表素質越整齊，圓點越大）
    """

    name = "TeamQuadrant"
    description = "跑團實力象限圖"
    filename = "team_quadrant.png"

    MIN_TEAM_SIZE = 5  # 最少人數門檻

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

        # 計算每個跑團的統計資料
        team_stats = (
            df[df["team"].notna()]
            .groupby("team")
            .agg(
                count=("chip_time_seconds", "count"),
                mean_seconds=("chip_time_seconds", "mean"),
                std_seconds=("chip_time_seconds", "std"),
            )
            .reset_index()
        )

        # 篩選人數達標的跑團
        team_stats = team_stats[team_stats["count"] >= self.MIN_TEAM_SIZE].copy()

        if len(team_stats) == 0:
            print(f"  跳過：無跑團人數達 {self.MIN_TEAM_SIZE} 人")
            return None

        # 處理 NaN 標準差（只有 1 人時）
        team_stats["std_seconds"] = team_stats["std_seconds"].fillna(0)

        # 計算圓點大小：標準差越小，圓點越大
        max_std = team_stats["std_seconds"].max()
        if max_std > 0:
            team_stats["size"] = (
                (max_std - team_stats["std_seconds"] + 300) / max_std * 200 + 50
            )
        else:
            team_stats["size"] = 150

        # 找出特殊團隊
        fastest_team = team_stats.loc[team_stats["mean_seconds"].idxmin()]
        most_consistent = team_stats.loc[team_stats["std_seconds"].idxmin()]
        largest_team = team_stats.loc[team_stats["count"].idxmax()]

        # 繪製圖表
        fig, ax = plt.subplots(figsize=(14, 10))

        # 散佈圖
        scatter = ax.scatter(
            team_stats["count"],
            team_stats["mean_seconds"],
            s=team_stats["size"],
            alpha=0.6,
            c=team_stats["std_seconds"],
            cmap="RdYlGn_r",  # 紅=高標準差（分散），綠=低標準差（整齊）
            edgecolors="black",
            linewidth=0.5,
        )

        # 標示前 10 大跑團名稱
        top_teams = team_stats.nlargest(10, "count")
        for _, row in top_teams.iterrows():
            ax.annotate(
                row["team"],
                (row["count"], row["mean_seconds"]),
                xytext=(5, 5),
                textcoords="offset points",
                fontsize=11,
                alpha=0.8,
            )

        # 標註特殊團隊（用不同顏色的框）
        special_teams = [
            (fastest_team, "★ 最快", "green", "lightgreen"),
            (most_consistent, "● 最整齊", "blue", "lightblue"),
            (largest_team, "■ 最大團", "orange", "moccasin"),
        ]

        # 確保不重複標註同一個團隊
        annotated_teams = set()
        legend_texts = []

        for team_row, label, edge_color, face_color in special_teams:
            team_name = team_row["team"]
            if team_name in annotated_teams:
                continue
            annotated_teams.add(team_name)

            # 畫圈標註
            ax.scatter(
                team_row["count"],
                team_row["mean_seconds"],
                s=350,
                facecolors="none",
                edgecolors=edge_color,
                linewidths=3,
                zorder=5,
            )

            # 加文字標籤
            ax.annotate(
                f"{label}\n{team_name}",
                (team_row["count"], team_row["mean_seconds"]),
                xytext=(15, -25),
                textcoords="offset points",
                fontsize=12,
                fontweight="bold",
                color=edge_color,
                bbox=dict(boxstyle="round,pad=0.3", facecolor=face_color, alpha=0.8),
                arrowprops=dict(arrowstyle="->", color=edge_color, lw=1.5),
            )

            # 準備圖例文字
            time_str = seconds_to_time_str(team_row["mean_seconds"], short=True)
            std_min = team_row["std_seconds"] / 60
            legend_texts.append(
                f"{label}: {team_name}\n  人數: {int(team_row['count'])}, 平均: {time_str}, 標準差: {std_min:.1f}分"
            )

        # 加入全體平均線
        overall_mean = df["chip_time_seconds"].mean()
        ax.axhline(
            y=overall_mean,
            color="red",
            linestyle="--",
            alpha=0.5,
            label=f"全體平均 ({seconds_to_time_str(overall_mean, short=True)})",
        )

        # 色條
        cbar = plt.colorbar(scatter, ax=ax)
        cbar.set_label("標準差（秒）\n越小越整齊", fontsize=13)
        cbar.ax.tick_params(labelsize=11)
        # 將色條刻度轉換為分鐘
        cbar_ticks = cbar.get_ticks()
        cbar.set_ticklabels([f"{int(t/60)}分" for t in cbar_ticks])

        # 標籤
        ax.set_xlabel("跑團人數", fontsize=16)
        ax.set_ylabel("平均完賽時間", fontsize=16)
        ax.set_title(
            f"跑團實力象限圖（門檻: {self.MIN_TEAM_SIZE} 人以上，共 {len(team_stats)} 團）",
            fontsize=18,
            fontweight="bold",
        )

        # Y 軸格式化為 時:分
        def format_time(x, pos):
            return seconds_to_time_str(x, short=True)

        ax.yaxis.set_major_formatter(mticker.FuncFormatter(format_time))
        ax.tick_params(axis='both', labelsize=13)

        # 反轉 Y 軸（時間短的在上面）
        ax.invert_yaxis()

        # 格線
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right", fontsize=12)

        # 統計資訊
        stats_text = (
            f"跑團數: {len(team_stats)}\n"
            f"總人數: {team_stats['count'].sum():,}\n"
            f"最大團: {int(largest_team['count'])} 人\n"
            f"全體平均: {seconds_to_time_str(overall_mean, short=True)}"
        )
        ax.text(
            0.02,
            0.02,
            stats_text,
            transform=ax.transAxes,
            fontsize=12,
            verticalalignment="bottom",
            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
        )

        # 特殊團隊資訊（右下角）
        special_info = "\n\n".join(legend_texts)
        ax.text(
            0.98,
            0.02,
            special_info,
            transform=ax.transAxes,
            fontsize=11,
            verticalalignment="bottom",
            horizontalalignment="right",
            bbox=dict(boxstyle="round", facecolor="white", alpha=0.9),
        )

        plt.tight_layout()
        return self.save_chart(fig, context)
