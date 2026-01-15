"""
分析執行器
執行個別分析配置
"""

from pathlib import Path
from typing import Union

from loguru import logger

from ..config.models import AnalysisConfig, DataSourceConfig, FullConfig
from ..config.registry import ProcessorRegistry
from ..core.context import AnalysisContext
from ..core.multi_race_context import MultiRaceContext, RaceData
from ..core.pipeline import AnalysisPipeline
from ..models.race_config import RaceConfig
from ..processors import DataLoaderProcessor


class AnalysisRunner:
    """個別分析執行器"""

    def __init__(
        self,
        full_config: FullConfig,
        base_dir: Path,
        output_base_dir: Path,
    ):
        """
        初始化執行器

        Args:
            full_config: 完整配置
            base_dir: 資料檔案的基礎目錄
            output_base_dir: 輸出基礎目錄
        """
        self.full_config = full_config
        self.base_dir = base_dir
        self.output_base_dir = output_base_dir

    def run(
        self,
        analysis: AnalysisConfig,
    ) -> Union[AnalysisContext, MultiRaceContext]:
        """
        執行分析

        Args:
            analysis: 分析配置

        Returns:
            完成的上下文（單賽事或多賽事）
        """
        logger.info(f"開始執行分析: {analysis.name}")

        if analysis.is_cross_race:
            return self._run_cross_race_analysis(analysis)
        else:
            return self._run_single_race_analysis(analysis)

    def _run_single_race_analysis(
        self,
        analysis: AnalysisConfig,
    ) -> AnalysisContext:
        """執行單賽事分析"""
        # 取得資料來源
        source_ref = analysis.data_sources[0]
        source_config = self.full_config.get_data_source(source_ref.source_id)

        if not source_config:
            raise ValueError(f"找不到資料來源: {source_ref.source_id}")

        # 建立 RaceConfig
        race_config = self._create_race_config(source_config)

        # 設定輸出目錄
        output_dir = self.output_base_dir / analysis.output_subdir

        # 更新 race_config 的輸出路徑
        race_config = RaceConfig(
            name=race_config.name,
            name_en=race_config.name_en,
            distance_km=race_config.distance_km,
            time_min_minutes=race_config.time_min_minutes,
            time_max_minutes=race_config.time_max_minutes,
            bin_size_minutes=race_config.bin_size_minutes,
            data_file=race_config.data_file,
            chart_dir=str(output_dir / "charts"),
            report_dir=str(output_dir / "reports"),
        )

        # 建立上下文
        context = AnalysisContext(
            race_config=race_config,
            base_dir=self.base_dir,
        )

        # 建立並執行 pipeline
        pipeline = self._build_pipeline(analysis.processors)
        context = pipeline.run(context)

        logger.info(f"分析完成: {analysis.name} (生成 {len(context.charts)} 張圖表)")
        return context

    def _run_cross_race_analysis(
        self,
        analysis: AnalysisConfig,
    ) -> MultiRaceContext:
        """執行跨賽事分析"""
        output_dir = self.output_base_dir / analysis.output_subdir

        # 建立多賽事上下文
        context = MultiRaceContext(
            analysis_id=analysis.id,
            analysis_name=analysis.name,
            output_dir=output_dir,
        )
        context.ensure_output_dirs()

        # 載入所有資料來源
        for source_ref in analysis.data_sources:
            source_config = self.full_config.get_data_source(source_ref.source_id)
            if not source_config:
                raise ValueError(f"找不到資料來源: {source_ref.source_id}")

            race_config = self._create_race_config(source_config)
            race_data = RaceData(
                source_id=source_ref.source_id,
                race_config=race_config,
                role=source_ref.role,
            )

            # 載入資料
            race_data = self._load_race_data(race_data, source_config)
            context.add_race(source_ref.source_id, race_data)

        # 執行跨賽事處理器
        for processor_name in analysis.processors:
            if not ProcessorRegistry.is_registered(processor_name):
                logger.warning(f"跳過未註冊的處理器: {processor_name}")
                continue

            processor = ProcessorRegistry.create(processor_name)

            # 檢查是否支援多賽事處理
            if hasattr(processor, "process_multi"):
                logger.info(f"執行跨賽事處理器: {processor_name}")
                context = processor.process_multi(context)
            else:
                logger.warning(
                    f"處理器 {processor_name} 不支援跨賽事分析，跳過"
                )

        logger.info(
            f"跨賽事分析完成: {analysis.name} "
            f"(生成 {len(context.charts)} 張圖表)"
        )
        return context

    def _create_race_config(self, source: DataSourceConfig) -> RaceConfig:
        """從 DataSourceConfig 建立 RaceConfig"""
        return RaceConfig(
            name=source.race_config.name,
            name_en=source.race_config.name_en,
            distance_km=source.race_config.distance_km,
            time_min_minutes=source.race_config.time_min_minutes,
            time_max_minutes=source.race_config.time_max_minutes,
            bin_size_minutes=source.race_config.bin_size_minutes,
            data_file=source.file,
        )

    def _build_pipeline(self, processor_names: list[str]) -> AnalysisPipeline:
        """根據處理器名稱建立 pipeline"""
        pipeline = AnalysisPipeline()

        # 如果沒有 DataLoader，自動加入
        if "DataLoaderProcessor" not in processor_names:
            pipeline.register(DataLoaderProcessor())

        for name in processor_names:
            if not ProcessorRegistry.is_registered(name):
                logger.warning(f"跳過未註冊的處理器: {name}")
                continue

            processor = ProcessorRegistry.create(name)
            pipeline.register(processor)

        return pipeline

    def _load_race_data(
        self,
        race_data: RaceData,
        source: DataSourceConfig,
    ) -> RaceData:
        """載入賽事資料"""
        import pandas as pd

        data_path = source.get_file_path(self.base_dir)

        if not data_path.exists():
            logger.warning(f"資料檔案不存在: {data_path}")
            return race_data

        # 讀取 JSONL
        df = pd.read_json(data_path, lines=True)
        race_data.df = df

        logger.info(f"載入 {source.name}: {len(df)} 筆資料")
        return race_data
