"""
性別年齡競爭力熱力圖 Processor
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from ...constants import AGE_GROUP_ORDER
from ...core.context import AnalysisContext
from ...utils.time_utils import seconds_to_time_str
from .base_chart import BaseChartProcessor


class GenderAgeHeatmapProcessor(BaseChartProcessor):
    """
    性別年齡競爭力熱力圖

    X 軸 = 年齡組
    Y 軸 = 性別
    顏色深淺 = 平均完賽時間（越深越快）
    """

    name = "GenderAgeHeatmap"
    description = "性別年齡競爭力熱力圖"
    filename = "gender_age_heatmap.png"

    def should_run(self, context: AnalysisContext) -> bool:
        """檢查是否有必要欄位"""
        if context.df is None:
            return False
        return "gender" in context.df.columns and "age_group" in context.df.columns

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        if not self.should_run(context):
            print("  跳過：缺少性別或年齡組資料")
            return None

        df = context.df

        # 計算各性別年齡組的平均完賽時間（秒）
        pivot_seconds = (
            df.groupby(["gender", "age_group"])["chip_time_seconds"]
            .mean()
            .unstack(fill_value=np.nan)
        )

        # 計算人數表格
        count_data = (
            df.groupby(["gender", "age_group"])
            .size()
            .unstack(fill_value=0)
        )

        # 過濾有效的年齡組（依據 constants 中的順序）
        valid_age_groups = [ag for ag in AGE_GROUP_ORDER if ag in pivot_seconds.columns]
        # 加入 Other 類別（如果有）
        other_groups = [col for col in pivot_seconds.columns if col not in AGE_GROUP_ORDER]
        ordered_columns = valid_age_groups + other_groups

        pivot_seconds = pivot_seconds.reindex(columns=ordered_columns)
        count_data = count_data.reindex(columns=ordered_columns, fill_value=0)

        # 確保性別順序
        gender_order = ["男", "女"]
        pivot_seconds = pivot_seconds.reindex([g for g in gender_order if g in pivot_seconds.index])
        count_data = count_data.reindex([g for g in gender_order if g in count_data.index], fill_value=0)

        if pivot_seconds.empty:
            print("  跳過：無有效資料")
            return None

        # 建立標註文字（時:分 格式 + 人數）
        annot_labels = []
        for gender in pivot_seconds.index:
            row_labels = []
            for age_group in pivot_seconds.columns:
                mean_val = pivot_seconds.loc[gender, age_group]
                count_val = count_data.loc[gender, age_group] if gender in count_data.index and age_group in count_data.columns else 0
                if pd.notna(mean_val):
                    time_str = seconds_to_time_str(mean_val, short=True)  # 使用短格式 H:MM
                    row_labels.append(f"{time_str}\n(n={int(count_val)})")
                else:
                    row_labels.append("-")
            annot_labels.append(row_labels)

        annot_array = np.array(annot_labels)

        # 繪製圖表
        fig, ax = plt.subplots(figsize=(16, 5))

        # 熱力圖（時間越短顏色越深 = 綠色）
        sns.heatmap(
            pivot_seconds,
            annot=annot_array,
            fmt="",
            cmap="RdYlGn_r",  # 紅=慢，綠=快
            ax=ax,
            cbar_kws={"label": "平均完賽時間（秒）"},
            linewidths=1,
            linecolor="white",
            annot_kws={"fontsize": 14},
        )

        # 修改 colorbar 的標籤為 時:分 格式
        cbar = ax.collections[0].colorbar
        cbar.set_label("平均完賽時間", fontsize=14)
        cbar.ax.tick_params(labelsize=12)
        # 取得 colorbar 的 tick 值並轉換為時:分格式
        ticks = cbar.get_ticks()
        cbar.set_ticklabels([seconds_to_time_str(t, short=True) for t in ticks])

        # 標籤
        ax.set_xlabel("年齡組", fontsize=16)
        ax.set_ylabel("性別", fontsize=16)
        ax.set_title(
            "性別年齡競爭力熱力圖（顏色越綠 = 速度越快）",
            fontsize=18,
            fontweight="bold",
        )

        # 調整 X/Y 軸標籤字體大小
        ax.set_xticklabels(ax.get_xticklabels(), rotation=0, ha="center", fontsize=14)
        ax.set_yticklabels(ax.get_yticklabels(), rotation=0, fontsize=14)

        # 找出最快的組合
        min_val = pivot_seconds.min().min()
        min_idx = pivot_seconds.stack().idxmin()
        fastest_gender, fastest_age = min_idx
        fastest_time = seconds_to_time_str(min_val, short=True)
        fastest_count = int(count_data.loc[fastest_gender, fastest_age])

        # 加入說明
        ax.text(
            1.18,
            0.5,
            f"★ 最快組合\n{fastest_gender} {fastest_age}\n平均 {fastest_time}\n(n={fastest_count})",
            transform=ax.transAxes,
            fontsize=13,
            verticalalignment="center",
            bbox=dict(boxstyle="round", facecolor="lightgreen", alpha=0.8),
        )

        plt.tight_layout()
        return self.save_chart(fig, context)
