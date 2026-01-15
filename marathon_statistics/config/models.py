"""
Config 資料模型
使用 Pydantic V2 定義三層架構配置
"""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class RaceConfigDef(BaseModel):
    """賽事配置定義"""

    name: str
    name_en: str
    distance_km: float
    time_min_minutes: int
    time_max_minutes: int
    bin_size_minutes: int = 5


class DataSourceConfig(BaseModel):
    """Level 3: 資料來源配置"""

    id: str
    name: str
    file: str  # 相對於 base_dir 的路徑
    gpx_file: str | None = None  # GPX 路線檔案（可選）
    race_config: RaceConfigDef

    def get_file_path(self, base_dir: Path) -> Path:
        """取得資料檔案的絕對路徑"""
        return base_dir / self.file

    def get_gpx_path(self, base_dir: Path) -> Path | None:
        """取得 GPX 檔案的絕對路徑"""
        if self.gpx_file:
            return base_dir / self.gpx_file
        return None


class DataSourceReference(BaseModel):
    """資料來源參照（用於分析配置中）"""

    source_id: str
    role: Literal["primary", "comparison", "baseline"] = "primary"


class ComparisonConfig(BaseModel):
    """跨賽事比較配置"""

    metrics: list[str] = Field(default_factory=list)
    normalize: bool = True
    highlight_differences: bool = True


class AnalysisConfig(BaseModel):
    """Level 2: 個別分析配置"""

    id: str
    name: str
    type: Literal["single_race", "cross_race", "multi_race"] = "single_race"
    processors: list[str]
    data_sources: list[DataSourceReference]
    output_subdir: str
    comparison_config: ComparisonConfig | None = None
    enabled: bool = True

    @property
    def is_cross_race(self) -> bool:
        """是否為跨賽事分析"""
        return self.type in ("cross_race", "multi_race")

    @property
    def primary_source_id(self) -> str | None:
        """取得主要資料來源 ID"""
        for ref in self.data_sources:
            if ref.role == "primary":
                return ref.source_id
        return self.data_sources[0].source_id if self.data_sources else None


class AnalysisGroupConfig(BaseModel):
    """Level 1: 大分析組配置"""

    id: str
    name: str
    description: str = ""
    output_dir: str
    analyses: list[AnalysisConfig]

    def get_analysis(self, analysis_id: str) -> AnalysisConfig | None:
        """根據 ID 取得分析配置"""
        for analysis in self.analyses:
            if analysis.id == analysis_id:
                return analysis
        return None

    def get_enabled_analyses(self) -> list[AnalysisConfig]:
        """取得所有啟用的分析"""
        return [a for a in self.analyses if a.enabled]


class FullConfig(BaseModel):
    """完整配置檔模型"""

    analysis_group: AnalysisGroupConfig
    data_sources: list[DataSourceConfig]

    def get_data_source(self, source_id: str) -> DataSourceConfig | None:
        """根據 ID 取得資料來源配置"""
        for ds in self.data_sources:
            if ds.id == source_id:
                return ds
        return None

    def validate_references(self) -> list[str]:
        """驗證所有資料來源參照是否有效，回傳錯誤訊息列表"""
        errors = []
        source_ids = {ds.id for ds in self.data_sources}

        for analysis in self.analysis_group.analyses:
            for ref in analysis.data_sources:
                if ref.source_id not in source_ids:
                    errors.append(
                        f"Analysis '{analysis.id}' references unknown "
                        f"data source '{ref.source_id}'"
                    )
        return errors
