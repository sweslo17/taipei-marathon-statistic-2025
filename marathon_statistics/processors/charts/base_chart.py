"""
圖表處理器基類
"""

from abc import abstractmethod
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ...core.base_processor import BaseProcessor
from ...core.context import AnalysisContext
from ...utils.chart_utils import (
    get_fixed_bins,
    get_x_ticks,
    add_statistics_lines,
    create_statistics_legend,
)


class BaseChartProcessor(BaseProcessor):
    """圖表處理器基類"""

    filename: str = "chart.png"

    def process(self, context: AnalysisContext) -> AnalysisContext:
        chart_path = self.generate_chart(context)
        if chart_path:
            context.charts.append(chart_path)
            print(f"已儲存: {chart_path}")
        return context

    @abstractmethod
    def generate_chart(self, context: AnalysisContext) -> Path | None:
        """
        生成圖表

        Args:
            context: 分析上下文

        Returns:
            圖表檔案路徑，失敗時返回 None
        """
        pass

    def get_bins(self, context: AnalysisContext) -> np.ndarray:
        """取得時間區間 bins"""
        return get_fixed_bins(
            context.race_config.time_min_minutes,
            context.race_config.time_max_minutes,
            context.race_config.bin_size_minutes,
        )

    def get_ticks(self, bins: np.ndarray) -> tuple[np.ndarray, list[str]]:
        """取得 X 軸刻度"""
        return get_x_ticks(bins)

    def add_stat_lines(
        self,
        ax: plt.Axes,
        stats: dict,
        bins: np.ndarray,
        use_chinese: bool = True,
    ) -> None:
        """添加統計線"""
        add_statistics_lines(ax, stats, bins, use_chinese)

    def create_legend(self, use_chinese: bool = True) -> list:
        """建立統計線圖例"""
        return create_statistics_legend(use_chinese)

    def save_chart(self, fig: plt.Figure, context: AnalysisContext) -> Path:
        """儲存圖表"""
        output_path = context.chart_dir / self.filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        return output_path
