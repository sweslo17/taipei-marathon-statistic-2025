"""
風險分析器
Risk Analyzer - 風險與波動性分析控制器
"""

from pathlib import Path

from .core.pipeline import AnalysisPipeline
from .core.context import AnalysisContext
from .models.race_config import RaceConfig
from .processors import (
    DataLoaderProcessor,
    CheckpointParserProcessor,
    StabilityCalculatorProcessor,
    RiskStaircaseProcessor,
    MonteCarloProcessor,
    SurvivalFunnelProcessor,
    ZombiePassingProcessor,
)


class RiskAnalyzer:
    """
    風險與波動性分析器

    分析內容:
    - Task 1: 風險階梯 (配速穩定度 vs DNF 率)
    - Task 3: Monte Carlo 模擬 (完賽時間機率分佈)
    - Task 4: 存活漏斗 (各檢查點 DNF 分析)
    - Task 5: 僵屍超車 (後段超車分析)

    使用方式：
    ```python
    # 執行風險分析
    analyzer = RiskAnalyzer(RaceConfig.full_marathon())
    analyzer.run()
    ```
    """

    def __init__(
        self,
        race_config: RaceConfig,
        base_dir: Path | None = None,
    ):
        """
        初始化風險分析器

        Args:
            race_config: 比賽設定
            base_dir: 基礎目錄（預設為當前目錄）
        """
        self.race_config = race_config
        self.base_dir = base_dir or Path(__file__).parent.parent
        self.pipeline = self._create_default_pipeline()

    def _create_default_pipeline(self) -> AnalysisPipeline:
        """建立預設處理管線"""
        pipeline = (
            AnalysisPipeline()
            # 資料處理（包含 DNF 資料）
            .register(DataLoaderProcessor(include_dnf=True))
            # 檢查點解析與穩定度計算
            .register(CheckpointParserProcessor())
            .register(StabilityCalculatorProcessor())
            # 風險分析圖表
            .register(RiskStaircaseProcessor())
            .register(MonteCarloProcessor())
            .register(SurvivalFunnelProcessor())
            .register(ZombiePassingProcessor())
        )
        return pipeline

    def run(self) -> AnalysisContext:
        """
        執行風險分析

        Returns:
            分析完成後的上下文
        """
        context = AnalysisContext(
            race_config=self.race_config,
            base_dir=self.base_dir,
        )

        print(f"\n{'='*60}")
        print(f"開始風險分析：{self.race_config.name}")
        print(f"{'='*60}\n")

        context = self.pipeline.run(context)

        print(f"\n{'='*60}")
        print(f"風險分析完成！共生成 {len(context.charts)} 張圖表")
        print(f"{'='*60}\n")

        return context


def create_risk_analyzer(
    data_file: str = 'brave_log_2025_data.jsonl',
    base_dir: Path | None = None,
) -> RiskAnalyzer:
    """
    建立風險分析器的便捷方法

    Args:
        data_file: 資料檔案名稱
        base_dir: 基礎目錄

    Returns:
        配置好的風險分析器
    """
    config = RaceConfig.full_marathon(data_file)
    return RiskAnalyzer(config, base_dir)
