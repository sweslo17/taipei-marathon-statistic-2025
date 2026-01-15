"""
跨賽事比較 Processor 基類
"""

from abc import abstractmethod

from ...core.base_processor import BaseProcessor
from ...core.multi_race_context import MultiRaceContext


class BaseComparisonProcessor(BaseProcessor):
    """跨賽事比較 Processor 基類"""

    name = "BaseComparison"
    description = "跨賽事比較基類"

    def process(self, context):
        """
        單賽事處理（不適用於比較類 Processor）

        Raises:
            NotImplementedError: 比較類 Processor 請使用 process_multi()
        """
        raise NotImplementedError(
            "比較類 Processor 請使用 process_multi() 方法"
        )

    @abstractmethod
    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """
        處理多賽事比較

        Args:
            context: 多賽事上下文，包含已載入的各賽事資料

        Returns:
            更新後的上下文，包含比較結果
        """
        pass

    def should_run_multi(self, context: MultiRaceContext) -> bool:
        """
        檢查是否應該執行此 Processor

        Args:
            context: 多賽事上下文

        Returns:
            True 如果至少有 2 個賽事資料
        """
        return len(context.races) >= 2
