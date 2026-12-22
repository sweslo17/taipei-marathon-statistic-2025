"""
重複參賽者分析資料模型
Repeat Runner Analysis Data Models
"""

from pydantic import BaseModel, Field


class MatchedRunner(BaseModel):
    """
    配對成功的跑者資料模型

    包含同一位跑者在台北馬與渣打馬的完賽資訊與耐力指數
    """

    name: str = Field(..., description="跑者姓名")
    gender: str = Field(..., description="性別 (男/女)")
    age_group: str = Field(..., description="分齡組 (兩場必須相同)")

    # 台北馬資料
    taipei_finish_seconds: float = Field(..., description="台北馬完賽時間（秒）")
    taipei_half_seconds: float = Field(..., description="台北馬前半程時間 CP5=21.097km（秒）")
    taipei_endurance_index: float = Field(
        ..., description="台北馬耐力係數 (後半/前半)"
    )

    # 渣打馬資料
    scm_finish_seconds: float = Field(..., description="渣打馬完賽時間（秒）")
    scm_half_seconds: float = Field(..., description="渣打馬前半程時間 CP2=20km（秒）")
    scm_endurance_index: float = Field(..., description="渣打馬耐力係數 (後半/前半)")

    # 比較指標
    time_diff_seconds: float = Field(
        ..., description="時間差 (SCM - Taipei)，負值表示進步"
    )

    # 可選的原始分段資料（用於分段配速箱型圖）
    taipei_segments: dict[str, float] | None = Field(
        default=None, description="台北馬各分段配速秒數"
    )
    scm_segments: dict[str, float] | None = Field(
        default=None, description="渣打馬各分段配速秒數"
    )

    @property
    def improved(self) -> bool:
        """是否進步（渣打馬比台北馬快）"""
        return self.time_diff_seconds < -120  # 進步超過 2 分鐘

    @property
    def declined(self) -> bool:
        """是否退步（渣打馬比台北馬慢）"""
        return self.time_diff_seconds > 120  # 退步超過 2 分鐘

    @property
    def unchanged(self) -> bool:
        """是否持平（差異在 2 分鐘以內）"""
        return abs(self.time_diff_seconds) <= 120


class MatcherStatistics(BaseModel):
    """配對統計結果"""

    total_taipei_runners: int = Field(..., description="台北馬總人數")
    total_scm_runners: int = Field(..., description="渣打馬總人數")
    matched_count: int = Field(..., description="配對成功人數")
    excluded_count: int = Field(..., description="因常見名字被排除人數")
    improved_count: int = Field(..., description="進步人數")
    declined_count: int = Field(..., description="退步人數")
    unchanged_count: int = Field(..., description="持平人數")
    avg_time_diff_seconds: float = Field(..., description="平均時間差（秒）")
