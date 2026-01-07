"""
風險分析資料模型
Risk Analysis Data Models
"""

from pydantic import BaseModel, ConfigDict


class StabilityMetrics(BaseModel):
    """配速穩定度指標"""
    model_config = ConfigDict(frozen=True)

    stability_rmse: float       # 配速 RMSE (越低越穩定)
    regression_slope: float     # 回歸斜率
    stability_level: int        # 穩定度等級 (1-5, 1=最穩定)
    stability_label: str        # 等級標籤 (e.g. "Level 1 (最穩定)")


class SimulationSeedData(BaseModel):
    """Monte Carlo 模擬種子資料"""
    model_config = ConfigDict(frozen=True)

    name: str                          # 群組名稱
    count: int                         # 樣本數
    second_half_ratio_mean: float      # 後半程/前半程比率平均值
    second_half_ratio_std: float       # 後半程/前半程比率標準差
    avg_stability_rmse: float          # 平均穩定度 RMSE


class SurvivalCheckpoint(BaseModel):
    """檢查點存活資料"""
    model_config = ConfigDict(frozen=True)

    checkpoint: str           # 檢查點名稱 (e.g. "5K", "10K")
    distance: float           # 距離（公里）
    active_runners: int       # 仍在賽道上的跑者數
    survival_rate: float      # 存活率 (%)
    dnf_at_segment: int       # 該分段 DNF 人數


class ZombiePassingResult(BaseModel):
    """僵屍超車分析結果"""
    model_config = ConfigDict(frozen=True)

    slowdown_group: str           # 掉速群組 (e.g. "嚴重掉速", "輕微掉速")
    net_positions_gained: float   # 淨超車人數（平均）
    sample_count: int             # 樣本數


class RiskStaircaseResult(BaseModel):
    """風險階梯分析結果"""
    model_config = ConfigDict(frozen=True)

    stability_level: int        # 穩定度等級 (1-5)
    runner_count: int           # 該等級人數
    dnf_count: int              # DNF 人數
    dnf_rate: float             # DNF 率 (%)
    avg_pace_decay: float       # 平均配速衰退比率


class MonteCarloResult(BaseModel):
    """Monte Carlo 模擬結果"""
    model_config = ConfigDict(frozen=True)

    group_name: str                # 群組名稱 (穩健型/暴衝型)
    n_simulations: int             # 模擬次數
    median_finish_seconds: float   # 完賽中位數 (秒)
    mean_finish_seconds: float     # 完賽平均值 (秒)
    std_finish_seconds: float      # 完賽標準差 (秒)
    fan_width_95ci_minutes: float  # 95% CI 寬度 (分鐘)


class RiskAnalysisResults(BaseModel):
    """完整風險分析結果"""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    # 風險階梯分析
    risk_staircase: list[RiskStaircaseResult]

    # 模擬種子資料
    simulation_seeds: dict[str, SimulationSeedData]

    # Monte Carlo 結果
    monte_carlo_results: dict[str, MonteCarloResult]

    # 存活漏斗
    survival_funnel: list[SurvivalCheckpoint]

    # 僵屍超車
    zombie_passing: list[ZombiePassingResult]

    # 摘要統計
    total_runners: int
    total_finishers: int
    total_dnf: int
    overall_dnf_rate: float

    def to_dict(self) -> dict:
        """轉換為字典供 context 儲存"""
        return {
            'total_runners': self.total_runners,
            'total_finishers': self.total_finishers,
            'total_dnf': self.total_dnf,
            'overall_dnf_rate': self.overall_dnf_rate,
            'risk_staircase': [r.model_dump() for r in self.risk_staircase],
            'simulation_seeds': {k: v.model_dump() for k, v in self.simulation_seeds.items()},
            'monte_carlo_results': {k: v.model_dump() for k, v in self.monte_carlo_results.items()},
            'survival_funnel': [s.model_dump() for s in self.survival_funnel],
            'zombie_passing': [z.model_dump() for z in self.zombie_passing],
        }
