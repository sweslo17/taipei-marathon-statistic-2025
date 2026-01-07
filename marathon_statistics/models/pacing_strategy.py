"""
配速策略分析資料模型
Pacing Strategy Analysis Data Models
"""

from typing import Any

import numpy as np
from pydantic import BaseModel, ConfigDict


class RunnerPacingFeatures(BaseModel):
    """每位跑者的配速特徵提取結果"""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    bib: str
    finish_time_seconds: float
    finish_group: str  # 'Sub 3', '3:00-3:30', etc.

    # 原始分段資料
    segment_paces: list[float]  # 每分段配速 (秒/km)
    segment_midpoints: list[float]  # X_mid 座標 (km)

    # 衍生特徵
    mean_pace: float  # 平均配速 = total_seconds / 42.195
    normalized_paces: list[float]  # NP 向量 = segment_pace / mean_pace

    # 線性回歸結果
    slope: float  # 斜率 m：負值 = 負配速
    intercept: float  # 截距 c
    r_squared: float  # R² 判定係數

    # 穩定度指標
    rmse: float  # 執行穩定度 (RMSE)
    crossover_point: float | None = None  # 回歸線與 y=1 的交點里程

    # 分類
    is_negative_splitter: bool = False
    cluster_label: int | None = None


class FinishGroupStats(BaseModel):
    """完賽時間群體統計"""
    model_config = ConfigDict(frozen=True)

    group_name: str
    count: int
    mean_slope: float
    std_slope: float
    mean_rmse: float
    std_rmse: float
    negative_split_ratio: float
    avg_crossover_point: float | None


class ClusterProfile(BaseModel):
    """K-Means 聚類剖面"""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    cluster_id: int
    centroid: Any  # np.ndarray - NP 向量中心
    count: int
    description: str  # 例如 "正配速", "負配速" 等
    mean_finish_time: float
    color: str


class RegressionCoefficients(BaseModel):
    """多元線性回歸結果"""
    model_config = ConfigDict(frozen=True)

    slope_coefficient: float  # |Slope| 的標準化係數
    rmse_coefficient: float  # RMSE 的標準化係數
    slope_t_stat: float
    rmse_t_stat: float
    slope_p_value: float
    rmse_p_value: float
    r_squared: float
    adjusted_r_squared: float


class PacingStrategyResults(BaseModel):
    """完整配速策略分析結果"""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    # 跑者層級資料
    runner_features: list[RunnerPacingFeatures]

    # 群體層級分析
    finish_group_stats: dict[str, FinishGroupStats]

    # 聚類結果
    cluster_profiles: list[ClusterProfile]

    # 回歸結果
    regression_coefficients: RegressionCoefficients

    # 最佳啟動點分析
    optimal_kickpoint_km: float | None
    kickpoint_quadratic_fit: tuple[float, float, float] | None = None  # (a, b, c) 係數

    # 摘要統計
    total_analyzed: int
    excluded_count: int
    negative_splitter_count: int

    def to_dict(self) -> dict:
        """轉換為字典供 context 儲存"""
        return {
            'total_analyzed': self.total_analyzed,
            'excluded_count': self.excluded_count,
            'negative_splitter_count': self.negative_splitter_count,
            'negative_splitter_ratio': (
                self.negative_splitter_count / self.total_analyzed
                if self.total_analyzed > 0 else 0
            ),
            'finish_group_stats': {
                k: {
                    'count': v.count,
                    'mean_slope': v.mean_slope,
                    'std_slope': v.std_slope,
                    'mean_rmse': v.mean_rmse,
                    'negative_split_ratio': v.negative_split_ratio,
                }
                for k, v in self.finish_group_stats.items()
            },
            'cluster_profiles': [
                {
                    'cluster_id': c.cluster_id,
                    'count': c.count,
                    'description': c.description,
                    'mean_finish_time': c.mean_finish_time,
                }
                for c in self.cluster_profiles
            ],
            'regression': {
                'slope_coefficient': self.regression_coefficients.slope_coefficient,
                'rmse_coefficient': self.regression_coefficients.rmse_coefficient,
                'r_squared': self.regression_coefficients.r_squared,
            },
            'optimal_kickpoint_km': self.optimal_kickpoint_km,
        }
