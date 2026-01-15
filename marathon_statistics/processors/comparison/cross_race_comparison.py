"""
跨賽事比較 Processor
生成跨賽事的統計比較圖表和報告
"""

from pathlib import Path

from loguru import logger

from ...core.multi_race_context import MultiRaceContext
from .base_comparison import BaseComparisonProcessor


class CrossRaceComparisonProcessor(BaseComparisonProcessor):
    """
    跨賽事比較 Processor

    比較維度：
    - 完賽時間分布比較
    - 性別比例比較
    - 年齡分布比較
    - 配速策略差異

    TODO: 實作以下功能
    1. _calculate_comparison_statistics(): 計算各賽事統計並比較
    2. _generate_distribution_comparison(): 完賽時間分布並排圖
    3. _generate_gender_comparison(): 性別比例堆疊長條圖
    4. _generate_age_comparison(): 年齡分布對比圖
    5. _generate_pacing_comparison(): 配速策略差異分析
    6. _generate_comparison_report(): 生成比較報告
    """

    name = "CrossRaceComparison"
    description = "跨賽事統計比較"
    filename = "cross_race_comparison.png"

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """
        執行跨賽事比較分析

        Args:
            context: 多賽事上下文

        Returns:
            更新後的上下文
        """
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料才能進行比較")
            return context

        context.ensure_output_dirs()

        logger.info(f"開始跨賽事比較: {len(context.races)} 個賽事")

        # TODO: 實作比較邏輯
        # 1. 計算各賽事統計
        # race_stats = self._calculate_comparison_statistics(context)

        # 2. 生成比較圖表
        # self._generate_distribution_comparison(context, race_stats)
        # self._generate_gender_comparison(context, race_stats)
        # self._generate_age_comparison(context, race_stats)
        # self._generate_pacing_comparison(context, race_stats)

        # 3. 生成比較報告
        # self._generate_comparison_report(context, race_stats)

        logger.info("跨賽事比較完成（骨架實作）")
        return context

    def _calculate_comparison_statistics(
        self, context: MultiRaceContext
    ) -> dict:
        """
        計算各賽事統計數據

        TODO: 實作
        - 對每個賽事計算: count, mean, median, std, Q1, Q3
        - 計算性別比例
        - 計算年齡分布
        - 計算配速策略分布
        """
        raise NotImplementedError("TODO: 實作統計計算")

    def _generate_distribution_comparison(
        self, context: MultiRaceContext, race_stats: dict
    ) -> Path | None:
        """
        生成完賽時間分布比較圖

        TODO: 實作
        - 使用 matplotlib 繪製並排直方圖
        - 或使用 seaborn 的 FacetGrid
        """
        raise NotImplementedError("TODO: 實作分布比較圖")

    def _generate_gender_comparison(
        self, context: MultiRaceContext, race_stats: dict
    ) -> Path | None:
        """
        生成性別比例比較圖

        TODO: 實作
        - 堆疊長條圖顯示各賽事男女比例
        """
        raise NotImplementedError("TODO: 實作性別比較圖")

    def _generate_age_comparison(
        self, context: MultiRaceContext, race_stats: dict
    ) -> Path | None:
        """
        生成年齡分布比較圖

        TODO: 實作
        - 群組長條圖顯示各年齡層在不同賽事的人數
        """
        raise NotImplementedError("TODO: 實作年齡比較圖")

    def _generate_pacing_comparison(
        self, context: MultiRaceContext, race_stats: dict
    ) -> Path | None:
        """
        生成配速策略比較圖

        TODO: 實作
        - 比較不同賽事跑者的配速策略分布
        - 正/負配速比例比較
        """
        raise NotImplementedError("TODO: 實作配速比較圖")

    def _generate_comparison_report(
        self, context: MultiRaceContext, race_stats: dict
    ) -> None:
        """
        生成比較報告

        TODO: 實作
        - Markdown 格式報告
        - 包含各維度的比較結論
        """
        raise NotImplementedError("TODO: 實作比較報告")
