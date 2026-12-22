from .data import DataLoaderProcessor
from .charts import (
    OverallDistributionProcessor,
    GenderComparisonProcessor,
    AgeGroupProcessor,
    NationalityDistributionProcessor,
    PacingEffectProcessor,
    TaiwanVsForeignProcessor,
    CountryRankingProcessor,
    GenderAgeDistributionProcessor,
    CoursePainProcessor,
    PacingStrategyProcessor,
    TeamQuadrantProcessor,
    TopTeamsBoxplotProcessor,
    GenderAgeHeatmapProcessor,
)
from .charts.risk import (
    RiskStaircaseProcessor,
    MonteCarloProcessor,
    SurvivalFunnelProcessor,
    ZombiePassingProcessor,
)
from .analysis import (
    CheckpointParserProcessor,
    StabilityCalculatorProcessor,
)
from .reports import StatisticsReportProcessor, AIReportProcessor
from .comparison import (
    BaseComparisonProcessor,
    CrossRaceComparisonProcessor,
    RepeatRunnerTrackerProcessor,
    # 跨賽事比較圖表
    SplitViolinProcessor,
    DifferenceBarProcessor,
    PacingStrategyStackedProcessor,
    ThresholdAchievementProcessor,
    TargetTimeDensityProcessor,
    PsychologyStackedProcessor,
    # 重複參賽者分析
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
    # Data
    'DataLoaderProcessor',
    # Analysis
    'CheckpointParserProcessor',
    'StabilityCalculatorProcessor',
    # Charts - Basic
    'OverallDistributionProcessor',
    'GenderComparisonProcessor',
    'AgeGroupProcessor',
    'NationalityDistributionProcessor',
    'PacingEffectProcessor',
    'TaiwanVsForeignProcessor',
    'CountryRankingProcessor',
    'GenderAgeDistributionProcessor',
    'CoursePainProcessor',
    'PacingStrategyProcessor',
    'TeamQuadrantProcessor',
    'TopTeamsBoxplotProcessor',
    'GenderAgeHeatmapProcessor',
    # Charts - Risk
    'RiskStaircaseProcessor',
    'MonteCarloProcessor',
    'SurvivalFunnelProcessor',
    'ZombiePassingProcessor',
    # Reports
    'StatisticsReportProcessor',
    'AIReportProcessor',
    # Comparison
    'BaseComparisonProcessor',
    'CrossRaceComparisonProcessor',
    'RepeatRunnerTrackerProcessor',
    # 跨賽事比較圖表
    'SplitViolinProcessor',
    'DifferenceBarProcessor',
    'PacingStrategyStackedProcessor',
    'ThresholdAchievementProcessor',
    'TargetTimeDensityProcessor',
    'PsychologyStackedProcessor',
    # 重複參賽者分析
    'BaseRepeatRunnerProcessor',
    'RepeatRunnerMatcherProcessor',
    'RepeatRunnerGenderPieProcessor',
    'RepeatRunnerAgePieProcessor',
    'RepeatRunnerSlopeProcessor',
    'RepeatRunnerConsistencyProcessor',
    'RepeatRunnerStrategyQuadrantProcessor',
    'RepeatRunnerBlandAltmanProcessor',
    'RepeatRunnerEnduranceKDEProcessor',
    'RepeatRunnerSegmentBoxplotProcessor',
    'RepeatRunnerWaterfallProcessor',
    'RepeatRunnerSummaryStatsProcessor',
]
