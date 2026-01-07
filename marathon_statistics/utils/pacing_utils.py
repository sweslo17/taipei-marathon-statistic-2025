"""
配速策略計算工具函數
Pacing Strategy Calculation Utilities
"""

from typing import Optional

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import scipy.stats as stats
from loguru import logger

from .checkpoint_utils import SEGMENTS

# 完賽時間分組（分鐘）
FINISH_GROUPS = {
    'Sub 3': (0, 180),
    '3:00-3:30': (180, 210),
    '3:30-4:00': (210, 240),
    '4:00-4:30': (240, 270),
    '4:30+': (270, float('inf')),
}

# 配速過濾閾值（秒/公里）
MIN_VALID_PACE = 120  # 2:00/km
MAX_VALID_PACE = 600  # 10:00/km


def get_finish_group(finish_time_seconds: float) -> str:
    """依完賽時間分類跑者"""
    minutes = finish_time_seconds / 60
    for group_name, (min_val, max_val) in FINISH_GROUPS.items():
        if min_val <= minutes < max_val:
            return group_name
    return '4:30+'


def extract_segment_times(raw_record: dict) -> Optional[list[tuple[float, float]]]:
    """
    從 raw_record 提取分段時間

    Returns:
        (segment_time_seconds, segment_distance_meters) 元組列表，
        若資料無效則返回 None
    """
    if not isinstance(raw_record, dict):
        return None

    checkpoints = raw_record.get('cp', {})
    if not checkpoints:
        return None

    segment_data = []
    prev_chip_time = 0

    for seg in SEGMENTS:
        cp_id = seg['id']
        cp_data = checkpoints.get(cp_id, {})

        if not cp_data:
            return None  # 缺少 checkpoint

        chip_time = cp_data.get('chip_time', 0)
        if chip_time <= prev_chip_time:
            return None  # 時間順序無效

        segment_time = chip_time - prev_chip_time
        segment_distance = seg['distance']

        segment_data.append((segment_time, segment_distance))
        prev_chip_time = chip_time

    return segment_data


def calculate_segment_paces(segment_data: list[tuple[float, float]]) -> list[float]:
    """計算每分段配速（秒/公里）"""
    paces = []
    for segment_time, segment_distance in segment_data:
        pace = segment_time / (segment_distance / 1000)
        paces.append(pace)
    return paces


def is_valid_pace(pace: float) -> bool:
    """檢查配速是否在有效範圍內"""
    return MIN_VALID_PACE <= pace <= MAX_VALID_PACE


def calculate_segment_midpoints() -> list[float]:
    """計算每分段的 X_mid 座標（公里）"""
    midpoints = []
    for seg in SEGMENTS:
        x_mid = (seg['start_km'] + seg['end_km']) / 2
        midpoints.append(x_mid)
    return midpoints


def normalize_paces(segment_paces: list[float], mean_pace: float) -> list[float]:
    """計算標準化配速向量 (NP = segment_pace / mean_pace)"""
    if mean_pace <= 0:
        return [1.0] * len(segment_paces)
    return [p / mean_pace for p in segment_paces]


def fit_linear_regression(
    x_values: np.ndarray,
    y_values: np.ndarray
) -> tuple[float, float, float]:
    """
    擬合線性回歸並返回斜率、截距、R²

    Args:
        x_values: X_mid 座標（公里）
        y_values: 標準化配速值

    Returns:
        (slope, intercept, r_squared)
    """
    X = x_values.reshape(-1, 1)
    y = y_values

    model = LinearRegression()
    model.fit(X, y)

    slope = float(model.coef_[0])
    intercept = float(model.intercept_)
    r_squared = float(model.score(X, y))

    return slope, intercept, r_squared


def calculate_rmse(
    x_values: np.ndarray,
    y_actual: np.ndarray,
    slope: float,
    intercept: float
) -> float:
    """計算 RMSE（執行穩定度）"""
    y_predicted = slope * x_values + intercept
    residuals = y_actual - y_predicted
    rmse = float(np.sqrt(np.mean(residuals ** 2)))
    return rmse


def calculate_crossover_point(slope: float, intercept: float) -> Optional[float]:
    """
    計算回歸線與 y=1 的交點

    公式: x = (1 - c) / m
    僅對負配速跑者 (m < 0) 有效
    """
    if slope >= 0 or abs(slope) < 1e-10:
        return None

    crossover = (1 - intercept) / slope

    # 驗證：應在賽道距離內
    if 0 <= crossover <= 42.195:
        return float(crossover)
    return None


def get_segment_weights() -> np.ndarray:
    """取得各分段的距離權重（歸一化）"""
    distances = np.array([seg['distance'] for seg in SEGMENTS])
    # 歸一化：總和為分段數量，使平均權重為 1
    weights = distances / distances.mean()
    return weights


def perform_kmeans_clustering(
    np_vectors: np.ndarray,
    n_clusters: int = 4,
    use_distance_weights: bool = True
) -> tuple[np.ndarray, np.ndarray]:
    """
    對標準化配速向量進行 K-Means 聚類

    Args:
        np_vectors: NP 向量矩陣 (n_samples, n_segments)
        n_clusters: 聚類數量
        use_distance_weights: 是否依里程加權

    Returns:
        (labels, centroids) - centroids 為原始空間的中心點
    """
    if use_distance_weights:
        # 依里程加權：乘以 sqrt(weight) 使歐氏距離平方後得到加權距離
        weights = get_segment_weights()
        sqrt_weights = np.sqrt(weights)
        weighted_vectors = np_vectors * sqrt_weights
    else:
        weighted_vectors = np_vectors

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(weighted_vectors)

    if use_distance_weights:
        # 將中心點轉換回原始空間
        centroids = kmeans.cluster_centers_ / sqrt_weights
    else:
        centroids = kmeans.cluster_centers_

    return labels, centroids


def perform_multiple_regression(
    y: np.ndarray,
    slope_abs: np.ndarray,
    rmse: np.ndarray
) -> dict:
    """
    執行多元線性回歸: Total_Seconds ~ |Slope| + RMSE

    返回標準化係數和統計量
    """
    # 標準化預測變數
    scaler = StandardScaler()
    X_raw = np.column_stack([slope_abs, rmse])
    X_std = scaler.fit_transform(X_raw)

    # 加入常數項
    X_with_const = np.column_stack([np.ones(len(y)), X_std])

    # OLS 回歸
    try:
        beta = np.linalg.lstsq(X_with_const, y, rcond=None)[0]
    except np.linalg.LinAlgError:
        logger.warning("線性回歸計算失敗，使用預設值")
        return {
            'slope_coefficient': 0.0,
            'rmse_coefficient': 0.0,
            'slope_t_stat': 0.0,
            'rmse_t_stat': 0.0,
            'slope_p_value': 1.0,
            'rmse_p_value': 1.0,
            'r_squared': 0.0,
            'adjusted_r_squared': 0.0,
        }

    # 計算統計量
    y_pred = X_with_const @ beta
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)

    if ss_tot == 0:
        r_squared = 0.0
    else:
        r_squared = 1 - (ss_res / ss_tot)

    n = len(y)
    p = 2  # 預測變數數量
    if n > p + 1:
        adjusted_r_squared = 1 - (1 - r_squared) * (n - 1) / (n - p - 1)
    else:
        adjusted_r_squared = r_squared

    # 標準誤差和 t 統計量
    if n > p + 1:
        mse = ss_res / (n - p - 1)
        try:
            var_beta = mse * np.linalg.inv(X_with_const.T @ X_with_const)
            se = np.sqrt(np.diag(var_beta))
            t_stats = beta / se
            p_values = 2 * (1 - stats.t.cdf(np.abs(t_stats), df=n - p - 1))
        except np.linalg.LinAlgError:
            t_stats = np.zeros(3)
            p_values = np.ones(3)
    else:
        t_stats = np.zeros(3)
        p_values = np.ones(3)

    return {
        'slope_coefficient': float(beta[1]),  # 標準化
        'rmse_coefficient': float(beta[2]),   # 標準化
        'slope_t_stat': float(t_stats[1]) if len(t_stats) > 1 else 0.0,
        'rmse_t_stat': float(t_stats[2]) if len(t_stats) > 2 else 0.0,
        'slope_p_value': float(p_values[1]) if len(p_values) > 1 else 1.0,
        'rmse_p_value': float(p_values[2]) if len(p_values) > 2 else 1.0,
        'r_squared': float(r_squared),
        'adjusted_r_squared': float(adjusted_r_squared),
    }


def fit_quadratic_kickpoint(
    crossover_points: np.ndarray,
    finish_times: np.ndarray
) -> tuple[np.ndarray, Optional[float]]:
    """
    擬合二次回歸以找出最佳啟動點

    y = ax^2 + bx + c
    最佳 x = -b / (2a)

    Returns:
        (係數 [a, b, c], 最佳 x)
    """
    # 擬合多項式
    coeffs = np.polyfit(crossover_points, finish_times, 2)

    # 找最小值（最佳啟動點）
    a, b, c = coeffs
    if a > 0:  # 拋物線開口向上
        optimal_x = -b / (2 * a)
        # 確保在合理範圍內
        if 0 <= optimal_x <= 42.195:
            return coeffs, float(optimal_x)
    return coeffs, None
