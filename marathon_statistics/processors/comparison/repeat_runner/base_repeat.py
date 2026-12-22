"""
重複參賽者圖表 Processor 基類
Base class for Repeat Runner Chart Processors
"""

from abc import abstractmethod
from pathlib import Path

from loguru import logger

from ....constants import RACE_COLORS, REPEAT_RUNNER_COLORS
from ....core.multi_race_context import MultiRaceContext
from ....models.repeat_runner import MatchedRunner
from ....utils.chart_utils import setup_chinese_font
from ..base_comparison import BaseComparisonProcessor


class BaseRepeatRunnerProcessor(BaseComparisonProcessor):
    """
    重複參賽者圖表 Processor 基類

    提供共用的方法和常數給所有重複參賽者圖表使用
    """

    name = "BaseRepeatRunner"
    description = "重複參賽者圖表基類"
    filename = "repeat_runner_chart.png"

    # 顏色定義
    TAIPEI_COLOR = RACE_COLORS['taipei']
    SCM_COLOR = RACE_COLORS['standard']
    IMPROVED_COLOR = REPEAT_RUNNER_COLORS['improved']
    DECLINED_COLOR = REPEAT_RUNNER_COLORS['declined']
    UNCHANGED_COLOR = REPEAT_RUNNER_COLORS['unchanged']

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """執行圖表生成"""
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料")
            return context

        # 檢查是否有配對資料
        matched_runners = context.get_comparison_result('matched_runners')
        if not matched_runners:
            logger.warning(f"{self.name}: 未找到配對跑者資料，請先執行 RepeatRunnerMatcherProcessor")
            return context

        context.ensure_output_dirs()
        self.setup_chart_style(context)

        # 生成圖表
        chart_path = self._generate_chart(context, matched_runners)
        if chart_path:
            context.charts.append(chart_path)
            logger.info(f"已儲存: {chart_path}")

        return context

    @abstractmethod
    def _generate_chart(
        self, context: MultiRaceContext, matched_runners: list[MatchedRunner]
    ) -> Path | None:
        """
        生成圖表

        Args:
            context: 多賽事上下文
            matched_runners: 配對成功的跑者列表

        Returns:
            圖表路徑
        """
        pass

    def _seconds_to_hhmm(self, seconds: float) -> str:
        """將秒數轉換為 HH:MM 格式"""
        total_minutes = int(seconds / 60)
        hours = total_minutes // 60
        minutes = total_minutes % 60
        return f"{hours}:{minutes:02d}"

    def _seconds_to_hhmmss(self, seconds: float) -> str:
        """將秒數轉換為 HH:MM:SS 格式"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def _pace_to_mmss(self, pace_seconds: float) -> str:
        """將配速秒/公里轉換為 MM:SS 格式"""
        minutes = int(pace_seconds // 60)
        secs = int(pace_seconds % 60)
        return f"{minutes}:{secs:02d}"

    def _get_race_names(self, context: MultiRaceContext) -> tuple[str, str]:
        """取得兩場賽事名稱"""
        races = list(context.races.values())
        taipei_name = "台北馬"
        scm_name = "渣打馬"

        for race in races:
            if 'taipei' in race.source_id.lower():
                taipei_name = race.race_config.name
            elif 'standard' in race.source_id.lower():
                scm_name = race.race_config.name

        return taipei_name, scm_name

    def _filter_valid_runners(
        self, matched_runners: list[MatchedRunner]
    ) -> list[MatchedRunner]:
        """
        過濾掉資料異常的跑者

        排除條件：
        1. 包含 NaN/Inf 值
        2. 完賽時間不合理 (≤0 或 <2小時 或 >8小時)
        3. 半程時間不合理 (≤0 或 ≥完賽時間)
        4. 耐力係數不合理 (<0.5 或 >2.5)
        """
        import math

        # 馬拉松合理完賽時間範圍
        MIN_FINISH_TIME = 2 * 3600  # 2 小時
        MAX_FINISH_TIME = 8 * 3600  # 8 小時

        # 合理耐力係數範圍
        MIN_ENDURANCE = 0.5
        MAX_ENDURANCE = 2.5

        valid = []
        filtered_reasons = []

        for r in matched_runners:
            # 檢查關鍵欄位是否為有效數值 (非 NaN/Inf)
            values_to_check = [
                r.taipei_finish_seconds,
                r.scm_finish_seconds,
                r.taipei_half_seconds,
                r.scm_half_seconds,
                r.taipei_endurance_index,
                r.scm_endurance_index,
                r.time_diff_seconds,
            ]

            if not all(not math.isnan(v) and not math.isinf(v) for v in values_to_check):
                filtered_reasons.append(f"{r.name}: NaN/Inf 值")
                continue

            # 檢查完賽時間是否合理
            if not (MIN_FINISH_TIME <= r.taipei_finish_seconds <= MAX_FINISH_TIME):
                filtered_reasons.append(
                    f"{r.name}: 台北馬時間異常 ({r.taipei_finish_seconds/3600:.2f}h)"
                )
                continue

            if not (MIN_FINISH_TIME <= r.scm_finish_seconds <= MAX_FINISH_TIME):
                filtered_reasons.append(
                    f"{r.name}: 渣打馬時間異常 ({r.scm_finish_seconds/3600:.2f}h)"
                )
                continue

            # 檢查半程時間是否合理
            if not (0 < r.taipei_half_seconds < r.taipei_finish_seconds):
                filtered_reasons.append(
                    f"{r.name}: 台北馬半程時間異常"
                )
                continue

            if not (0 < r.scm_half_seconds < r.scm_finish_seconds):
                filtered_reasons.append(
                    f"{r.name}: 渣打馬半程時間異常"
                )
                continue

            # 檢查耐力係數是否合理
            if not (MIN_ENDURANCE <= r.taipei_endurance_index <= MAX_ENDURANCE):
                filtered_reasons.append(
                    f"{r.name}: 台北馬耐力係數異常 ({r.taipei_endurance_index:.2f})"
                )
                continue

            if not (MIN_ENDURANCE <= r.scm_endurance_index <= MAX_ENDURANCE):
                filtered_reasons.append(
                    f"{r.name}: 渣打馬耐力係數異常 ({r.scm_endurance_index:.2f})"
                )
                continue

            valid.append(r)

        filtered_count = len(matched_runners) - len(valid)
        if filtered_count > 0:
            logger.debug(
                f"過濾掉 {filtered_count} 位資料異常的跑者 "
                f"({len(matched_runners)} -> {len(valid)})"
            )
            for reason in filtered_reasons[:10]:
                logger.debug(f"  - {reason}")
            if len(filtered_reasons) > 10:
                logger.debug(f"  ... 還有 {len(filtered_reasons) - 10} 位")

        return valid
