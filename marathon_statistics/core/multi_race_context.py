"""
多賽事分析上下文
支援跨賽事和多賽事比較分析
"""

from pathlib import Path
from typing import Any

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

from ..models.race_config import RaceConfig


class RaceData(BaseModel):
    """單一賽事資料容器"""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    source_id: str
    race_config: RaceConfig
    df: pd.DataFrame | None = None
    statistics: dict[str, Any] = Field(default_factory=dict)
    role: str = "primary"

    def set_statistic(self, key: str, value: Any) -> None:
        """設定統計資料"""
        self.statistics[key] = value

    def get_statistic(self, key: str, default: Any = None) -> Any:
        """取得統計資料"""
        return self.statistics.get(key, default)


class MultiRaceContext(BaseModel):
    """
    多賽事分析上下文

    用於跨賽事比較分析，可同時載入多個賽事的資料
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    # 分析元資料
    analysis_id: str
    analysis_name: str
    output_dir: Path

    # 多賽事資料
    races: dict[str, RaceData] = Field(default_factory=dict)

    # 比較結果
    comparison_results: dict[str, Any] = Field(default_factory=dict)

    # 已生成的圖表路徑
    charts: list[Path] = Field(default_factory=list)

    # 已生成的報告文字
    reports: list[str] = Field(default_factory=list)

    use_chinese: bool = True

    @property
    def primary_race(self) -> RaceData | None:
        """取得主要賽事資料"""
        for race in self.races.values():
            if race.role == "primary":
                return race
        # 如果沒有標記為 primary，回傳第一個
        return next(iter(self.races.values()), None)

    @property
    def comparison_races(self) -> list[RaceData]:
        """取得所有比較用的賽事資料"""
        return [r for r in self.races.values() if r.role == "comparison"]

    @property
    def all_races(self) -> list[RaceData]:
        """取得所有賽事資料"""
        return list(self.races.values())

    def add_race(self, source_id: str, race_data: RaceData) -> None:
        """新增賽事資料"""
        self.races[source_id] = race_data

    def get_race(self, source_id: str) -> RaceData | None:
        """根據 ID 取得賽事資料"""
        return self.races.get(source_id)

    def set_comparison_result(self, key: str, value: Any) -> None:
        """設定比較結果"""
        self.comparison_results[key] = value

    def get_comparison_result(self, key: str, default: Any = None) -> Any:
        """取得比較結果"""
        return self.comparison_results.get(key, default)

    @property
    def chart_dir(self) -> Path:
        """圖表輸出目錄"""
        return self.output_dir / "charts"

    @property
    def report_dir(self) -> Path:
        """報告輸出目錄"""
        return self.output_dir / "reports"

    @property
    def data_dir(self) -> Path:
        """資料輸出目錄"""
        return self.output_dir / "data"

    def ensure_output_dirs(self) -> None:
        """確保輸出目錄存在"""
        self.chart_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def get_all_statistics(self) -> dict[str, Any]:
        """取得所有統計資料（供報告使用）"""
        result = {
            "analysis_id": self.analysis_id,
            "analysis_name": self.analysis_name,
            "races": {},
            "comparison": self.comparison_results,
        }

        for source_id, race_data in self.races.items():
            result["races"][source_id] = {
                "name": race_data.race_config.name,
                "role": race_data.role,
                "statistics": race_data.statistics,
            }

        return result
