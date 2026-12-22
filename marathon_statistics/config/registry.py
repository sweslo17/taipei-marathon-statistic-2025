"""
Processor 註冊表
提供動態建立 Processor 實例的功能
"""

from typing import Type

from loguru import logger

from ..core.base_processor import BaseProcessor


class ProcessorRegistry:
    """Processor 註冊表"""

    _registry: dict[str, Type[BaseProcessor]] = {}
    _initialized: bool = False

    @classmethod
    def register(cls, name: str, processor_class: Type[BaseProcessor]) -> None:
        """
        註冊 Processor 類別

        Args:
            name: Processor 名稱
            processor_class: Processor 類別
        """
        cls._registry[name] = processor_class
        logger.debug(f"Registered processor: {name}")

    @classmethod
    def get(cls, name: str) -> Type[BaseProcessor]:
        """
        根據名稱取得 Processor 類別

        Args:
            name: Processor 名稱

        Returns:
            Processor 類別

        Raises:
            ValueError: 找不到指定的 Processor
        """
        cls._ensure_initialized()
        if name not in cls._registry:
            raise ValueError(
                f"Unknown processor: {name}. "
                f"Available: {', '.join(cls.list_all())}"
            )
        return cls._registry[name]

    @classmethod
    def create(cls, name: str, **kwargs) -> BaseProcessor:
        """
        根據名稱建立 Processor 實例

        Args:
            name: Processor 名稱
            **kwargs: 傳遞給 Processor 建構子的參數

        Returns:
            Processor 實例
        """
        processor_class = cls.get(name)
        return processor_class(**kwargs)

    @classmethod
    def list_all(cls) -> list[str]:
        """
        列出所有已註冊的 Processor 名稱

        Returns:
            Processor 名稱列表
        """
        cls._ensure_initialized()
        return sorted(cls._registry.keys())

    @classmethod
    def is_registered(cls, name: str) -> bool:
        """檢查 Processor 是否已註冊"""
        cls._ensure_initialized()
        return name in cls._registry

    @classmethod
    def _ensure_initialized(cls) -> None:
        """確保註冊表已初始化"""
        if not cls._initialized:
            cls._auto_register()
            cls._initialized = True

    @classmethod
    def _auto_register(cls) -> None:
        """自動註冊所有內建 Processors"""
        from ..processors import (
            # Data
            DataLoaderProcessor,
            # Analysis
            CheckpointParserProcessor,
            StabilityCalculatorProcessor,
            # Charts - Basic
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
            # Charts - Risk
            RiskStaircaseProcessor,
            MonteCarloProcessor,
            SurvivalFunnelProcessor,
            ZombiePassingProcessor,
            # Reports
            StatisticsReportProcessor,
            AIReportProcessor,
            # Comparison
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

        processors = {
            # Data
            "DataLoaderProcessor": DataLoaderProcessor,
            # Analysis
            "CheckpointParserProcessor": CheckpointParserProcessor,
            "StabilityCalculatorProcessor": StabilityCalculatorProcessor,
            # Charts - Basic
            "OverallDistributionProcessor": OverallDistributionProcessor,
            "GenderComparisonProcessor": GenderComparisonProcessor,
            "AgeGroupProcessor": AgeGroupProcessor,
            "NationalityDistributionProcessor": NationalityDistributionProcessor,
            "PacingEffectProcessor": PacingEffectProcessor,
            "TaiwanVsForeignProcessor": TaiwanVsForeignProcessor,
            "CountryRankingProcessor": CountryRankingProcessor,
            "GenderAgeDistributionProcessor": GenderAgeDistributionProcessor,
            "CoursePainProcessor": CoursePainProcessor,
            "PacingStrategyProcessor": PacingStrategyProcessor,
            "TeamQuadrantProcessor": TeamQuadrantProcessor,
            "TopTeamsBoxplotProcessor": TopTeamsBoxplotProcessor,
            "GenderAgeHeatmapProcessor": GenderAgeHeatmapProcessor,
            # Charts - Risk
            "RiskStaircaseProcessor": RiskStaircaseProcessor,
            "MonteCarloProcessor": MonteCarloProcessor,
            "SurvivalFunnelProcessor": SurvivalFunnelProcessor,
            "ZombiePassingProcessor": ZombiePassingProcessor,
            # Reports
            "StatisticsReportProcessor": StatisticsReportProcessor,
            "AIReportProcessor": AIReportProcessor,
            # Comparison
            "CrossRaceComparisonProcessor": CrossRaceComparisonProcessor,
            "RepeatRunnerTrackerProcessor": RepeatRunnerTrackerProcessor,
            # 跨賽事比較圖表
            "SplitViolinProcessor": SplitViolinProcessor,
            "DifferenceBarProcessor": DifferenceBarProcessor,
            "PacingStrategyStackedProcessor": PacingStrategyStackedProcessor,
            "ThresholdAchievementProcessor": ThresholdAchievementProcessor,
            "TargetTimeDensityProcessor": TargetTimeDensityProcessor,
            "PsychologyStackedProcessor": PsychologyStackedProcessor,
            # 重複參賽者分析
            "RepeatRunnerMatcherProcessor": RepeatRunnerMatcherProcessor,
            "RepeatRunnerGenderPieProcessor": RepeatRunnerGenderPieProcessor,
            "RepeatRunnerAgePieProcessor": RepeatRunnerAgePieProcessor,
            "RepeatRunnerSlopeProcessor": RepeatRunnerSlopeProcessor,
            "RepeatRunnerConsistencyProcessor": RepeatRunnerConsistencyProcessor,
            "RepeatRunnerStrategyQuadrantProcessor": RepeatRunnerStrategyQuadrantProcessor,
            "RepeatRunnerBlandAltmanProcessor": RepeatRunnerBlandAltmanProcessor,
            "RepeatRunnerEnduranceKDEProcessor": RepeatRunnerEnduranceKDEProcessor,
            "RepeatRunnerSegmentBoxplotProcessor": RepeatRunnerSegmentBoxplotProcessor,
            "RepeatRunnerWaterfallProcessor": RepeatRunnerWaterfallProcessor,
            "RepeatRunnerSummaryStatsProcessor": RepeatRunnerSummaryStatsProcessor,
        }

        for name, processor_class in processors.items():
            cls.register(name, processor_class)

        logger.info(f"已註冊 {len(processors)} 個 Processors")
