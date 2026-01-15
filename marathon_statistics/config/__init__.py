"""
Config 模組
提供 YAML 配置檔載入和驗證
"""

from .models import (
    AnalysisConfig,
    AnalysisGroupConfig,
    ComparisonConfig,
    DataSourceConfig,
    DataSourceReference,
    FullConfig,
    RaceConfigDef,
)
from .loader import ConfigLoader
from .registry import ProcessorRegistry

__all__ = [
    # Models
    "RaceConfigDef",
    "DataSourceConfig",
    "DataSourceReference",
    "ComparisonConfig",
    "AnalysisConfig",
    "AnalysisGroupConfig",
    "FullConfig",
    # Loader
    "ConfigLoader",
    # Registry
    "ProcessorRegistry",
]
