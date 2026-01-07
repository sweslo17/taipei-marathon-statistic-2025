"""
AI 報告生成處理器（預留）
"""

from typing import Any, Protocol
from pathlib import Path

from ...core.base_processor import BaseProcessor
from ...core.context import AnalysisContext


class AIClient(Protocol):
    """AI Client 協定"""

    def generate_report(self, statistics: dict[str, Any]) -> str:
        """
        生成報告

        Args:
            statistics: 統計資料字典

        Returns:
            生成的報告文字
        """
        ...


class AIReportProcessor(BaseProcessor):
    """
    AI 報告生成處理器

    使用方式：
    ```python
    # 建立你的 AI client（需實作 AIClient 協定）
    class MyAIClient:
        def generate_report(self, statistics: dict) -> str:
            # 呼叫 AI API 生成報告
            ...

    # 使用 AI 報告處理器
    pipeline.register(AIReportProcessor(ai_client=MyAIClient()))
    ```
    """

    name = "AIReport"
    description = "使用 AI 生成分析報告"

    def __init__(self, ai_client: AIClient | None = None, output_filename: str = "AI_REPORT.md"):
        """
        初始化 AI 報告處理器

        Args:
            ai_client: AI 客戶端（需實作 generate_report 方法）
            output_filename: 輸出檔案名稱
        """
        self.ai_client = ai_client
        self.output_filename = output_filename

    def should_run(self, context: AnalysisContext) -> bool:
        """只有在設定 AI client 時才執行"""
        return self.ai_client is not None

    def process(self, context: AnalysisContext) -> AnalysisContext:
        if self.ai_client is None:
            return context

        print("正在使用 AI 生成報告...")

        # 收集所有統計資料
        statistics = self._collect_statistics(context)

        # 呼叫 AI 生成報告
        report = self.ai_client.generate_report(statistics)

        # 儲存報告
        output_path = context.report_dir / self.output_filename
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)

        print(f"AI 報告已儲存: {output_path}")
        context.reports.append(report)

        return context

    def _collect_statistics(self, context: AnalysisContext) -> dict[str, Any]:
        """
        收集所有統計資料供 AI 使用

        Args:
            context: 分析上下文

        Returns:
            統計資料字典
        """
        return {
            'race_config': {
                'name': context.race_config.name,
                'name_en': context.race_config.name_en,
                'distance_km': context.race_config.distance_km,
                'time_range': context.race_config.time_range_str,
            },
            'runner_count': len(context.df) if context.df is not None else 0,
            'statistics': context.get_all_statistics(),
            'charts_generated': [str(p.name) for p in context.charts],
        }


# 範例 AI Client 實作（可供參考）
class ExampleAIClient:
    """
    範例 AI Client 實作

    這是一個範例，展示如何實作 AI Client。
    實際使用時請替換為真正的 AI API 呼叫。
    """

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key

    def generate_report(self, statistics: dict[str, Any]) -> str:
        """生成報告（範例實作）"""
        # 這裡可以呼叫 OpenAI、Anthropic 等 AI API
        # 以下是簡單的範例

        config = statistics.get('race_config', {})
        runner_count = statistics.get('runner_count', 0)
        stats = statistics.get('statistics', {})

        report = f"""# {config.get('name', '馬拉松')} 成績分析報告

## 概要

- 比賽項目：{config.get('name_en', 'Marathon')}
- 距離：{config.get('distance_km', 42.195)} 公里
- 統計範圍：{config.get('time_range', 'N/A')}
- 完賽人數：{runner_count:,} 人

## 統計摘要

（此處為 AI 生成的分析內容...）

---
*本報告由 AI 自動生成*
"""
        return report
