"""
統計結果資料模型
"""

from pydantic import BaseModel


class StatisticsResult(BaseModel):
    """統計結果"""
    model_config = {'frozen': True}

    group: str                   # 分組名稱
    count: int                   # 人數
    mean_seconds: float          # 平均時間（秒）
    mean_time_str: str           # 平均時間字串
    mean_pace: str               # 平均配速
    median_seconds: float        # 中位數時間（秒）
    median_time_str: str         # 中位數時間字串
    median_pace: str             # 中位數配速
    std_seconds: float           # 標準差（秒）
    std_time_str: str            # 標準差字串
    cv: float                    # 變異係數 (%)
    q1_seconds: float            # Q1（秒）
    q1_time_str: str             # Q1 字串
    q1_pace: str                 # Q1 配速
    q3_seconds: float            # Q3（秒）
    q3_time_str: str             # Q3 字串
    q3_pace: str                 # Q3 配速

    def to_dict(self) -> dict:
        """轉換為字典"""
        return self.model_dump()
