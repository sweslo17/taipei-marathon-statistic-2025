"""
Monte Carlo 模擬工具函數
Monte Carlo Simulation Utilities
"""

import numpy as np
from loguru import logger


def run_monte_carlo_simulation(
    seed_data: dict,
    half_marathon_time_seconds: float = 7200,  # 2:00:00
    n_simulations: int = 5000,
    random_seed: int = 42
) -> dict:
    """
    執行 Monte Carlo 模擬，預測穩健型 vs 暴衝型跑者的完賽時間分佈

    Args:
        seed_data: 包含 'stable' 和 'unstable' 群組參數的字典
                   每個群組需有 second_half_ratio_mean 和 second_half_ratio_std
        half_marathon_time_seconds: 假設的半馬時間（秒）
        n_simulations: 模擬次數
        random_seed: 隨機種子（確保可重現）

    Returns:
        包含模擬結果的字典
    """
    logger.info(f"執行 Monte Carlo 模擬 (n={n_simulations})...")
    np.random.seed(random_seed)

    half_time = half_marathon_time_seconds

    # 模擬穩健型跑者的後半程時間
    stable_second_half = np.random.normal(
        seed_data['stable']['second_half_ratio_mean'] * half_time,
        seed_data['stable']['second_half_ratio_std'] * half_time,
        n_simulations
    )

    # 模擬暴衝型跑者的後半程時間
    unstable_second_half = np.random.normal(
        seed_data['unstable']['second_half_ratio_mean'] * half_time,
        seed_data['unstable']['second_half_ratio_std'] * half_time,
        n_simulations
    )

    # 計算完賽時間
    stable_finish = half_time + stable_second_half
    unstable_finish = half_time + unstable_second_half

    return {
        'half_time': half_time,
        'n_simulations': n_simulations,
        'stable': {
            'second_half_times': stable_second_half,
            'finish_times': stable_finish,
            'median_finish': float(np.median(stable_finish)),
            'mean_finish': float(np.mean(stable_finish)),
            'std_finish': float(np.std(stable_finish)),
        },
        'unstable': {
            'second_half_times': unstable_second_half,
            'finish_times': unstable_finish,
            'median_finish': float(np.median(unstable_finish)),
            'mean_finish': float(np.mean(unstable_finish)),
            'std_finish': float(np.std(unstable_finish)),
        }
    }


def interpolate_trajectories(
    half_time: float,
    second_half_times: np.ndarray,
    distances: np.ndarray
) -> np.ndarray:
    """
    內插計算不同距離點的累積時間軌跡

    Args:
        half_time: 半馬時間（秒）
        second_half_times: 後半程時間陣列 (n_simulations,)
        distances: 要計算的距離點（公里）

    Returns:
        各距離點的累積時間矩陣 (n_distances, n_simulations)
    """
    half_distance = 21.097
    full_distance = 42.195

    results = []
    for d in distances:
        progress = (d - half_distance) / (full_distance - half_distance)
        times_at_d = half_time + second_half_times * progress
        results.append(times_at_d)

    return np.array(results)


def calculate_percentiles(
    trajectories: np.ndarray,
    percentiles: list[float] | None = None
) -> dict[str, np.ndarray]:
    """
    計算軌跡矩陣各距離點的百分位數

    Args:
        trajectories: 軌跡矩陣 (n_distances, n_simulations)
        percentiles: 要計算的百分位數列表，預設 [2.5, 25, 50, 75, 97.5]

    Returns:
        各百分位數的時間序列字典
    """
    if percentiles is None:
        percentiles = [2.5, 25, 50, 75, 97.5]

    return {
        f'p{p}': np.percentile(trajectories, p, axis=1)
        for p in percentiles
    }


def calculate_fan_width(percentiles: dict[str, np.ndarray]) -> dict:
    """
    計算扇形圖寬度（95% CI）

    Args:
        percentiles: 百分位數字典

    Returns:
        包含起點和終點扇形寬度的字典
    """
    return {
        'width_start': float(percentiles['p97.5'][0] - percentiles['p2.5'][0]),
        'width_end': float(percentiles['p97.5'][-1] - percentiles['p2.5'][-1]),
    }


def minutes_to_time_str(minutes: float) -> str:
    """
    將分鐘數轉換為時間字串 (H:MM)

    Args:
        minutes: 分鐘數

    Returns:
        格式化的時間字串
    """
    hours = int(minutes // 60)
    mins = int(minutes % 60)
    return f'{hours}:{mins:02d}'


def seconds_to_time_str(seconds: float) -> str:
    """
    將秒數轉換為時間字串 (H:MM:SS)

    Args:
        seconds: 秒數

    Returns:
        格式化的時間字串
    """
    hours = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f'{hours}:{mins:02d}:{secs:02d}'
