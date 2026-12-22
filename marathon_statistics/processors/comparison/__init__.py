"""
跨賽事比較 Processors
"""

from .base_comparison import BaseComparisonProcessor
from .cross_race_comparison import CrossRaceComparisonProcessor
from .repeat_runner_tracker import RepeatRunnerTrackerProcessor

# 跨賽事比較圖表
from .split_violin import SplitViolinProcessor
from .difference_bar import DifferenceBarProcessor
from .pacing_strategy_stacked import PacingStrategyStackedProcessor
from .threshold_achievement import ThresholdAchievementProcessor
from .target_time_density import TargetTimeDensityProcessor
from .psychology_stacked import PsychologyStackedProcessor

# 重複參賽者分析
from .repeat_runner import (
    BaseRepeatRunnerProcessor,
    RepeatRunnerMatcherProcessor,
    RepeatRunnerGenderPieProcessor,
    RepeatRunnerAgePieProcessor,
    RepeatRunnerSlopeProcessor,
    RepeatRunnerConsistencyProcessor,
    RepeatRunnerStrategyQuadrantProcessor,
    RepeatRunnerBlandAltmanProcessor,
    RepeatRunnerEnduranceKDEProcessor,
    RepeatRunnerSegmentBoxplotProcessor,
    RepeatRunnerWaterfallProcessor,
    RepeatRunnerSummaryStatsProcessor,
)

__all__ = [
    "BaseComparisonProcessor",
    "CrossRaceComparisonProcessor",
    "RepeatRunnerTrackerProcessor",
    # 跨賽事比較圖表
    "SplitViolinProcessor",
    "DifferenceBarProcessor",
    "PacingStrategyStackedProcessor",
    "ThresholdAchievementProcessor",
    "TargetTimeDensityProcessor",
    "PsychologyStackedProcessor",
    # 重複參賽者分析
    "BaseRepeatRunnerProcessor",
    "RepeatRunnerMatcherProcessor",
    "RepeatRunnerGenderPieProcessor",
    "RepeatRunnerAgePieProcessor",
    "RepeatRunnerSlopeProcessor",
    "RepeatRunnerConsistencyProcessor",
    "RepeatRunnerStrategyQuadrantProcessor",
    "RepeatRunnerBlandAltmanProcessor",
    "RepeatRunnerEnduranceKDEProcessor",
    "RepeatRunnerSegmentBoxplotProcessor",
    "RepeatRunnerWaterfallProcessor",
    "RepeatRunnerSummaryStatsProcessor",
]
