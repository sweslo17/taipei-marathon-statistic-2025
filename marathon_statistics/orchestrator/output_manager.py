"""
輸出目錄管理器
管理分析輸出的目錄結構和摘要
"""

import json
from datetime import datetime
from pathlib import Path

from loguru import logger

from ..config.models import AnalysisGroupConfig


class OutputManager:
    """分析輸出目錄管理器"""

    def __init__(self, base_output_dir: Path | str):
        """
        初始化管理器

        Args:
            base_output_dir: 基礎輸出目錄
        """
        self.base_output_dir = Path(base_output_dir)

    def create_group_output(
        self,
        group_id: str,
        with_timestamp: bool = True,
    ) -> Path:
        """
        建立分析組的輸出目錄

        Args:
            group_id: 分析組 ID
            with_timestamp: 是否加入時間戳記子目錄

        Returns:
            輸出目錄路徑
        """
        if with_timestamp:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_dir = self.base_output_dir / group_id / timestamp
        else:
            output_dir = self.base_output_dir / group_id

        output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"建立輸出目錄: {output_dir}")
        return output_dir

    def create_analysis_output(
        self,
        group_output_dir: Path,
        analysis_subdir: str,
    ) -> Path:
        """
        建立個別分析的輸出目錄

        Args:
            group_output_dir: 分析組輸出目錄
            analysis_subdir: 分析子目錄名稱

        Returns:
            分析輸出目錄路徑
        """
        output_dir = group_output_dir / analysis_subdir
        (output_dir / "charts").mkdir(parents=True, exist_ok=True)
        (output_dir / "reports").mkdir(parents=True, exist_ok=True)

        return output_dir

    def write_summary(
        self,
        output_dir: Path,
        group: AnalysisGroupConfig,
        results: dict,
    ) -> Path:
        """
        寫入執行摘要

        Args:
            output_dir: 輸出目錄
            group: 分析組配置
            results: 執行結果字典

        Returns:
            摘要檔案路徑
        """
        success_count = sum(
            1 for r in results.values() if r.get("status") == "success"
        )
        failed_count = sum(
            1 for r in results.values() if r.get("status") == "failed"
        )

        summary = {
            "group_id": group.id,
            "group_name": group.name,
            "description": group.description,
            "executed_at": datetime.now().isoformat(),
            "output_dir": str(output_dir),
            "results": results,
            "summary": {
                "total": len(results),
                "success": success_count,
                "failed": failed_count,
            },
        }

        summary_path = output_dir / "execution_summary.json"
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        logger.info(f"執行摘要已寫入: {summary_path}")
        return summary_path

    def get_latest_output(self, group_id: str) -> Path | None:
        """
        取得最新的輸出目錄

        Args:
            group_id: 分析組 ID

        Returns:
            最新輸出目錄路徑，如果不存在則回傳 None
        """
        group_dir = self.base_output_dir / group_id
        if not group_dir.exists():
            return None

        # 找出最新的時間戳記目錄
        timestamp_dirs = sorted(
            [d for d in group_dir.iterdir() if d.is_dir()],
            reverse=True,
        )

        return timestamp_dirs[0] if timestamp_dirs else None
