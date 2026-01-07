"""
比賽設定模型
支援全馬、半馬等不同比賽類型
"""

from pathlib import Path

from pydantic import BaseModel


class RaceConfig(BaseModel):
    """比賽設定"""
    model_config = {'frozen': True}

    name: str                    # 比賽名稱 "全馬" / "半馬"
    name_en: str                 # 英文名稱 "Full Marathon" / "Half Marathon"
    distance_km: float           # 距離（公里）
    time_min_minutes: int        # 統計範圍下限（分鐘）
    time_max_minutes: int        # 統計範圍上限（分鐘）
    bin_size_minutes: int        # 時間區間大小（分鐘）
    data_file: str               # 資料檔案名
    chart_dir: str = 'chart'     # 圖表輸出目錄
    report_dir: str = 'report'   # 報告輸出目錄

    @classmethod
    def full_marathon(cls, data_file: str = 'brave_log_2025_data.jsonl') -> 'RaceConfig':
        """全程馬拉松設定"""
        return cls(
            name='全馬',
            name_en='Full Marathon',
            distance_km=42.195,
            time_min_minutes=120,   # 2:00
            time_max_minutes=330,   # 5:30
            bin_size_minutes=5,
            data_file=data_file,
        )

    @classmethod
    def half_marathon(cls, data_file: str = 'brave_log_2025_half_data.jsonl') -> 'RaceConfig':
        """半程馬拉松設定"""
        return cls(
            name='半馬',
            name_en='Half Marathon',
            distance_km=21.0975,
            time_min_minutes=60,    # 1:00
            time_max_minutes=180,   # 3:00
            bin_size_minutes=5,
            data_file=data_file,
        )

    @property
    def time_range_str(self) -> str:
        """取得時間範圍字串"""
        from ..utils.time_utils import minutes_to_hmm
        return f"{minutes_to_hmm(self.time_min_minutes)} ~ {minutes_to_hmm(self.time_max_minutes)}"

    def get_chart_path(self, base_dir: Path) -> Path:
        """取得圖表輸出路徑"""
        return base_dir / self.chart_dir

    def get_report_path(self, base_dir: Path) -> Path:
        """取得報告輸出路徑"""
        return base_dir / self.report_dir
