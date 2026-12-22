"""
重複參賽者分析模組
Repeat Runner Analysis Module

分析同時參加 2025 台北馬拉松與 2026 渣打馬拉松的跑者
"""

from .matcher import RepeatRunnerMatcherProcessor
from .base_repeat import BaseRepeatRunnerProcessor
from .basic_pie import (
    RepeatRunnerGenderPieProcessor,
    RepeatRunnerAgePieProcessor,
)
from .slope_chart import RepeatRunnerSlopeProcessor
from .consistency_scatter import RepeatRunnerConsistencyProcessor
from .strategy_quadrant import RepeatRunnerStrategyQuadrantProcessor
from .bland_altman import RepeatRunnerBlandAltmanProcessor
from .endurance_kde import RepeatRunnerEnduranceKDEProcessor
from .segment_boxplot import RepeatRunnerSegmentBoxplotProcessor
from .waterfall import RepeatRunnerWaterfallProcessor
from .summary_stats import RepeatRunnerSummaryStatsProcessor

__all__ = [
    # 基類
    "BaseRepeatRunnerProcessor",
    # 配對器
    "RepeatRunnerMatcherProcessor",
    # 圖表 Processors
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
