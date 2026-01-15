"""
分析組執行器
協調整個分析組的執行
"""

from pathlib import Path
from typing import Union

from loguru import logger

from ..config.loader import ConfigLoader
from ..config.models import FullConfig
from ..core.context import AnalysisContext
from ..core.multi_race_context import MultiRaceContext
from .analysis_runner import AnalysisRunner
from .output_manager import OutputManager


class AnalysisGroupRunner:
    """分析組執行器"""

    def __init__(
        self,
        base_dir: Path | str | None = None,
        output_dir: Path | str | None = None,
        config_dir: Path | str | None = None,
    ):
        """
        初始化執行器

        Args:
            base_dir: 資料檔案的基礎目錄（預設為當前目錄）
            output_dir: 輸出目錄（預設為 outputs/）
            config_dir: 配置檔目錄（預設為 configs/）
        """
        self.base_dir = Path(base_dir) if base_dir else Path.cwd()
        self.output_dir = (
            Path(output_dir) if output_dir else self.base_dir / "outputs"
        )
        self.config_loader = ConfigLoader(
            config_dir or self.base_dir / "configs"
        )
        self.output_manager = OutputManager(self.output_dir)

    def run_group(
        self,
        config_path: str | Path,
        analysis_ids: list[str] | None = None,
        with_timestamp: bool = True,
    ) -> dict:
        """
        執行分析組

        Args:
            config_path: 配置檔路徑
            analysis_ids: 要執行的分析 ID 列表（None 表示執行所有）
            with_timestamp: 是否在輸出目錄加入時間戳記

        Returns:
            執行結果摘要
        """
        # 載入配置
        config = self.config_loader.load(config_path)
        group = config.analysis_group

        logger.info("=" * 60)
        logger.info(f"開始分析組: {group.name}")
        logger.info(f"說明: {group.description}")
        logger.info("=" * 60)

        # 建立輸出目錄
        group_output_dir = self.output_manager.create_group_output(
            group.id, with_timestamp
        )

        # 篩選要執行的分析
        analyses_to_run = group.get_enabled_analyses()
        if analysis_ids:
            analyses_to_run = [
                a for a in analyses_to_run if a.id in analysis_ids
            ]

        if not analyses_to_run:
            logger.warning("沒有要執行的分析")
            return {}

        logger.info(f"將執行 {len(analyses_to_run)} 個分析")

        # 建立執行器
        runner = AnalysisRunner(
            full_config=config,
            base_dir=self.base_dir,
            output_base_dir=group_output_dir,
        )

        # 執行分析
        results = {}
        for analysis in analyses_to_run:
            try:
                logger.info(f"  -> 執行: {analysis.name}")
                context = runner.run(analysis)

                # 記錄結果
                chart_count = len(context.charts)
                results[analysis.id] = {
                    "status": "success",
                    "name": analysis.name,
                    "type": analysis.type,
                    "charts": chart_count,
                    "output_dir": str(group_output_dir / analysis.output_subdir),
                }
                logger.info(f"     完成: 生成 {chart_count} 張圖表")

            except Exception as e:
                logger.error(f"  -> 失敗: {e}")
                results[analysis.id] = {
                    "status": "failed",
                    "name": analysis.name,
                    "type": analysis.type,
                    "error": str(e),
                }

        # 寫入摘要
        self.output_manager.write_summary(group_output_dir, group, results)

        # 顯示結果摘要
        self._print_summary(results)

        return results

    def run_single_analysis(
        self,
        config_path: str | Path,
        analysis_id: str,
        with_timestamp: bool = True,
    ) -> Union[AnalysisContext, MultiRaceContext]:
        """
        執行單一分析

        Args:
            config_path: 配置檔路徑
            analysis_id: 要執行的分析 ID
            with_timestamp: 是否在輸出目錄加入時間戳記

        Returns:
            執行完成的上下文
        """
        config = self.config_loader.load(config_path)
        group = config.analysis_group

        analysis = group.get_analysis(analysis_id)
        if not analysis:
            raise ValueError(f"找不到分析: {analysis_id}")

        # 建立輸出目錄
        group_output_dir = self.output_manager.create_group_output(
            group.id, with_timestamp
        )

        # 建立並執行
        runner = AnalysisRunner(
            full_config=config,
            base_dir=self.base_dir,
            output_base_dir=group_output_dir,
        )

        return runner.run(analysis)

    def list_analyses(self, config_path: str | Path) -> list[dict]:
        """
        列出配置中的所有分析

        Args:
            config_path: 配置檔路徑

        Returns:
            分析資訊列表
        """
        config = self.config_loader.load(config_path)
        return [
            {
                "id": a.id,
                "name": a.name,
                "type": a.type,
                "enabled": a.enabled,
                "data_sources": [ds.source_id for ds in a.data_sources],
            }
            for a in config.analysis_group.analyses
        ]

    def list_groups(self) -> list[dict]:
        """
        列出所有可用的分析組

        Returns:
            分析組摘要列表
        """
        return self.config_loader.list_analysis_group_summaries()

    def _print_summary(self, results: dict) -> None:
        """顯示執行結果摘要"""
        success = sum(1 for r in results.values() if r["status"] == "success")
        failed = sum(1 for r in results.values() if r["status"] == "failed")

        logger.info("=" * 60)
        logger.info("執行結果摘要")
        logger.info("=" * 60)

        for analysis_id, result in results.items():
            status = "✓" if result["status"] == "success" else "✗"
            logger.info(f"  [{status}] {result['name']}")
            if result["status"] == "success":
                logger.info(f"      圖表: {result['charts']} 張")
                logger.info(f"      輸出: {result['output_dir']}")
            else:
                logger.info(f"      錯誤: {result['error']}")

        logger.info("-" * 60)
        logger.info(f"成功: {success}, 失敗: {failed}, 總計: {len(results)}")
        logger.info("=" * 60)
