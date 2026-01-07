"""
風險分析圖表基類
Base Risk Chart Processor
"""

from pathlib import Path

import matplotlib.pyplot as plt

from ...charts.base_chart import BaseChartProcessor
from ....core.context import AnalysisContext


class BaseRiskChartProcessor(BaseChartProcessor):
    """風險分析圖表處理器基類"""

    # 共用色盤
    COLORS = {
        'stable': '#2E86AB',      # 藍色 - 穩健型
        'unstable': '#E94F37',    # 紅色 - 暴衝型
        'primary': '#3498db',
        'secondary': '#e74c3c',
        'gradient': ['#2ecc71', '#f1c40f', '#e67e22', '#e74c3c', '#9b59b6'],
    }

    def save_chart(self, fig: plt.Figure, context: AnalysisContext, filename: str = None) -> Path:
        """儲存圖表（支援自訂檔名）"""
        if filename is None:
            filename = self.filename
        output_path = context.chart_dir / filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)
        return output_path
