"""
馬拉松分析器
主控制器，整合所有處理器
"""

from pathlib import Path

from .core.pipeline import AnalysisPipeline
from .core.context import AnalysisContext
from .models.race_config import RaceConfig
from .processors import (
    DataLoaderProcessor,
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
    StatisticsReportProcessor,
    AIReportProcessor,
)


class MarathonAnalyzer:
    """
    馬拉松成績分析器

    使用方式：
    ```python
    # 全馬分析
    analyzer = MarathonAnalyzer(RaceConfig.full_marathon())
    analyzer.run()

    # 半馬分析
    analyzer = MarathonAnalyzer(RaceConfig.half_marathon())
    analyzer.run()

    # 自訂 Pipeline
    analyzer = MarathonAnalyzer(RaceConfig.full_marathon())
    analyzer.pipeline.remove("PacingEffect")  # 移除某個處理器
    analyzer.run()
    ```
    """

    def __init__(
        self,
        race_config: RaceConfig,
        base_dir: Path | None = None,
        ai_client=None,
    ):
        """
        初始化分析器

        Args:
            race_config: 比賽設定
            base_dir: 基礎目錄（預設為當前目錄）
            ai_client: AI 客戶端（可選，用於生成 AI 報告）
        """
        self.race_config = race_config
        self.base_dir = base_dir or Path(__file__).parent.parent
        self.ai_client = ai_client
        self.pipeline = self._create_default_pipeline()

    def _create_default_pipeline(self) -> AnalysisPipeline:
        """建立預設處理管線"""
        pipeline = (
            AnalysisPipeline()
            # 資料處理
            .register(DataLoaderProcessor())
            # 圖表生成
            .register(OverallDistributionProcessor())
            .register(GenderComparisonProcessor())
            .register(AgeGroupProcessor())
            .register(NationalityDistributionProcessor())
            .register(PacingEffectProcessor())
            .register(TaiwanVsForeignProcessor())
            .register(CountryRankingProcessor())
            .register(GenderAgeDistributionProcessor())
            .register(CoursePainProcessor())
            .register(PacingStrategyProcessor())
            # 報告生成
            .register(StatisticsReportProcessor())
            .register(AIReportProcessor(ai_client=self.ai_client))
        )
        return pipeline

    def run(self) -> AnalysisContext:
        """
        執行分析

        Returns:
            分析完成後的上下文
        """
        context = AnalysisContext(
            race_config=self.race_config,
            base_dir=self.base_dir,
        )

        print(f"\n{'='*60}")
        print(f"開始分析：{self.race_config.name}")
        print(f"{'='*60}\n")

        context = self.pipeline.run(context)

        print(f"\n{'='*60}")
        print(f"分析完成！共生成 {len(context.charts)} 張圖表")
        print(f"{'='*60}\n")

        return context


def create_full_marathon_analyzer(
    data_file: str = 'brave_log_2025_data.jsonl',
    base_dir: Path | None = None,
    ai_client=None,
) -> MarathonAnalyzer:
    """
    建立全馬分析器的便捷方法

    Args:
        data_file: 資料檔案名稱
        base_dir: 基礎目錄
        ai_client: AI 客戶端

    Returns:
        配置好的分析器
    """
    config = RaceConfig.full_marathon(data_file)
    return MarathonAnalyzer(config, base_dir, ai_client)


def create_half_marathon_analyzer(
    data_file: str = 'brave_log_2025_half_data.jsonl',
    base_dir: Path | None = None,
    ai_client=None,
) -> MarathonAnalyzer:
    """
    建立半馬分析器的便捷方法

    Args:
        data_file: 資料檔案名稱
        base_dir: 基礎目錄
        ai_client: AI 客戶端

    Returns:
        配置好的分析器
    """
    config = RaceConfig.half_marathon(data_file)
    return MarathonAnalyzer(config, base_dir, ai_client)
