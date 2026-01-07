"""
分析上下文
在 Processor 之間傳遞共享資料
"""

from pathlib import Path
from typing import Any

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

from ..models.race_config import RaceConfig


class AnalysisContext(BaseModel):
    """分析上下文，在 Processor 之間傳遞資料"""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    race_config: RaceConfig
    base_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent)
    df: pd.DataFrame | None = None
    use_chinese: bool = True

    # 儲存各種統計結果
    _statistics: dict[str, Any] = {}

    # 已生成的圖表路徑
    charts: list[Path] = Field(default_factory=list)

    # 已生成的報告文字
    reports: list[str] = Field(default_factory=list)

    def __init__(self, **data):
        super().__init__(**data)
        # 初始化私有屬性
        object.__setattr__(self, '_statistics', {})

    def get_statistic(self, key: str, default: Any = None) -> Any:
        """取得統計資料"""
        return self._statistics.get(key, default)

    def set_statistic(self, key: str, value: Any) -> None:
        """設定統計資料"""
        self._statistics[key] = value

    def has_statistic(self, key: str) -> bool:
        """檢查是否有該統計資料"""
        return key in self._statistics

    @property
    def chart_dir(self) -> Path:
        """取得圖表輸出目錄"""
        return self.race_config.get_chart_path(self.base_dir)

    @property
    def report_dir(self) -> Path:
        """取得報告輸出目錄"""
        return self.race_config.get_report_path(self.base_dir)

    def ensure_output_dirs(self) -> None:
        """確保輸出目錄存在"""
        self.chart_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)

    def get_all_statistics(self) -> dict[str, Any]:
        """取得所有統計資料（供 AI 報告使用）"""
        return {
            'race_config': {
                'name': self.race_config.name,
                'name_en': self.race_config.name_en,
                'distance_km': self.race_config.distance_km,
                'time_range': self.race_config.time_range_str,
            },
            **self._statistics,
        }
