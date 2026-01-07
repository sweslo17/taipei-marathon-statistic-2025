"""
分析管線
管理 Processor 的執行順序
"""

from typing import TYPE_CHECKING

from .base_processor import BaseProcessor

if TYPE_CHECKING:
    from .context import AnalysisContext


class AnalysisPipeline:
    """分析管線，管理 Processor 執行順序"""

    def __init__(self):
        self._processors: list[BaseProcessor] = []

    def register(self, processor: BaseProcessor) -> 'AnalysisPipeline':
        """
        註冊處理器（支援鏈式呼叫）

        Args:
            processor: 要註冊的處理器

        Returns:
            self，支援鏈式呼叫
        """
        self._processors.append(processor)
        return self

    def insert_before(self, target_name: str, processor: BaseProcessor) -> 'AnalysisPipeline':
        """
        在指定處理器之前插入

        Args:
            target_name: 目標處理器名稱
            processor: 要插入的處理器

        Returns:
            self，支援鏈式呼叫

        Raises:
            ValueError: 找不到目標處理器
        """
        for i, p in enumerate(self._processors):
            if p.name == target_name:
                self._processors.insert(i, processor)
                return self
        raise ValueError(f"Processor '{target_name}' not found")

    def insert_after(self, target_name: str, processor: BaseProcessor) -> 'AnalysisPipeline':
        """
        在指定處理器之後插入

        Args:
            target_name: 目標處理器名稱
            processor: 要插入的處理器

        Returns:
            self，支援鏈式呼叫

        Raises:
            ValueError: 找不到目標處理器
        """
        for i, p in enumerate(self._processors):
            if p.name == target_name:
                self._processors.insert(i + 1, processor)
                return self
        raise ValueError(f"Processor '{target_name}' not found")

    def remove(self, name: str) -> 'AnalysisPipeline':
        """
        移除指定處理器

        Args:
            name: 處理器名稱

        Returns:
            self，支援鏈式呼叫
        """
        self._processors = [p for p in self._processors if p.name != name]
        return self

    def get_processor(self, name: str) -> BaseProcessor | None:
        """
        取得指定處理器

        Args:
            name: 處理器名稱

        Returns:
            處理器，找不到時返回 None
        """
        for p in self._processors:
            if p.name == name:
                return p
        return None

    def list_processors(self) -> list[str]:
        """列出所有處理器名稱"""
        return [p.name for p in self._processors]

    def run(self, context: 'AnalysisContext') -> 'AnalysisContext':
        """
        執行管線中的所有處理器

        Args:
            context: 分析上下文

        Returns:
            執行完成後的分析上下文
        """
        for processor in self._processors:
            if processor.should_run(context):
                print(f"執行: {processor.name}")
                context = processor.process(context)
        return context

    def __len__(self) -> int:
        return len(self._processors)

    def __repr__(self) -> str:
        names = ', '.join(p.name for p in self._processors)
        return f"<AnalysisPipeline: [{names}]>"
