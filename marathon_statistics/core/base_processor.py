"""
Processor 基類
所有處理器都繼承自此類
"""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .context import AnalysisContext


class BaseProcessor(ABC):
    """處理器基類"""

    name: str = "BaseProcessor"
    description: str = "Base processor class"

    @abstractmethod
    def process(self, context: 'AnalysisContext') -> 'AnalysisContext':
        """
        處理並返回更新後的 context

        Args:
            context: 分析上下文

        Returns:
            更新後的分析上下文
        """
        pass

    def should_run(self, context: 'AnalysisContext') -> bool:
        """
        判斷是否應該執行此處理器

        Args:
            context: 分析上下文

        Returns:
            是否執行
        """
        return True

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}: {self.name}>"
