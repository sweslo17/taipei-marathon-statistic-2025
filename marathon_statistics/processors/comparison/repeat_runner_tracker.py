"""
重複參賽者追蹤 Processor
追蹤同一批跑者在不同賽事的表現變化
"""

from pathlib import Path

from loguru import logger

from ...core.multi_race_context import MultiRaceContext
from .base_comparison import BaseComparisonProcessor


class RepeatRunnerTrackerProcessor(BaseComparisonProcessor):
    """
    重複參賽者追蹤 Processor

    功能：
    - 識別在多個賽事都有參加的跑者
    - 追蹤其完賽時間變化
    - 分析進步/退步趨勢
    - 計算進步幅度統計

    TODO: 實作以下功能
    1. _find_repeat_runners(): 根據姓名/號碼布識別重複跑者
    2. _calculate_performance_changes(): 計算時間變化
    3. _generate_improvement_chart(): 進步/退步分布圖
    4. _generate_individual_trends(): 個人趨勢圖（可選）
    5. _generate_tracker_report(): 生成追蹤報告
    """

    name = "RepeatRunnerTracker"
    description = "重複參賽者表現追蹤"
    filename = "repeat_runner_analysis.png"

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """
        執行重複參賽者追蹤分析

        Args:
            context: 多賽事上下文

        Returns:
            更新後的上下文
        """
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料才能追蹤重複參賽者")
            return context

        context.ensure_output_dirs()

        logger.info("開始追蹤重複參賽者")

        # TODO: 實作追蹤邏輯
        # 1. 識別重複參賽者
        # repeat_runners = self._find_repeat_runners(context)
        # logger.info(f"找到 {len(repeat_runners)} 位重複參賽者")

        # 2. 計算表現變化
        # performance_changes = self._calculate_performance_changes(
        #     context, repeat_runners
        # )

        # 3. 生成圖表
        # self._generate_improvement_chart(context, performance_changes)

        # 4. 生成報告
        # self._generate_tracker_report(context, repeat_runners, performance_changes)

        logger.info("重複參賽者追蹤完成（骨架實作）")
        return context

    def _find_repeat_runners(self, context: MultiRaceContext) -> list[dict]:
        """
        識別重複參賽者

        TODO: 實作
        - 根據姓名比對（需處理中英文、空格等問題）
        - 可選：根據號碼布比對（如果跨賽事一致）
        - 回傳格式：[{'name': str, 'races': {source_id: row_data, ...}}, ...]
        """
        raise NotImplementedError("TODO: 實作重複跑者識別")

    def _calculate_performance_changes(
        self, context: MultiRaceContext, repeat_runners: list[dict]
    ) -> list[dict]:
        """
        計算表現變化

        TODO: 實作
        - 計算各跑者在不同賽事的完賽時間差
        - 計算進步/退步幅度（秒或百分比）
        - 統計進步/退步人數
        """
        raise NotImplementedError("TODO: 實作表現變化計算")

    def _generate_improvement_chart(
        self, context: MultiRaceContext, performance_changes: list[dict]
    ) -> Path | None:
        """
        生成進步/退步分布圖

        TODO: 實作
        - 直方圖顯示時間變化分布
        - 標示進步/退步的人數
        - 標示平均進步幅度
        """
        raise NotImplementedError("TODO: 實作進步分布圖")

    def _generate_tracker_report(
        self,
        context: MultiRaceContext,
        repeat_runners: list[dict],
        performance_changes: list[dict],
    ) -> None:
        """
        生成追蹤報告

        TODO: 實作
        - Markdown 格式報告
        - 包含重複參賽者統計
        - 進步/退步分析結論
        - 進步最多的跑者列表
        """
        raise NotImplementedError("TODO: 實作追蹤報告")
