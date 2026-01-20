"""
跨賽事比較 Processor 基類
"""

from abc import abstractmethod

import pandas as pd
from loguru import logger

from ...core.base_processor import BaseProcessor
from ...core.multi_race_context import MultiRaceContext, RaceData
from ...utils.chart_utils import setup_chinese_font


class BaseComparisonProcessor(BaseProcessor):
    """跨賽事比較 Processor 基類"""

    name = "BaseComparison"
    description = "跨賽事比較基類"

    def process(self, context):
        """
        單賽事處理（不適用於比較類 Processor）

        Raises:
            NotImplementedError: 比較類 Processor 請使用 process_multi()
        """
        raise NotImplementedError(
            "比較類 Processor 請使用 process_multi() 方法"
        )

    @abstractmethod
    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """
        處理多賽事比較

        Args:
            context: 多賽事上下文，包含已載入的各賽事資料

        Returns:
            更新後的上下文，包含比較結果
        """
        pass

    def should_run_multi(self, context: MultiRaceContext) -> bool:
        """
        檢查是否應該執行此 Processor

        Args:
            context: 多賽事上下文

        Returns:
            True 如果至少有 2 個賽事資料
        """
        return len(context.races) >= 2

    def ensure_chip_time_seconds(self, race_data: RaceData) -> None:
        """
        確保 DataFrame 有 chip_time_seconds 欄位

        如果欄位不存在，嘗試從 raw_record 中提取晶片時間。

        Args:
            race_data: 賽事資料
        """
        if race_data.df is None:
            return

        df = race_data.df

        if 'chip_time_seconds' in df.columns:
            return

        logger.info(f"為 {race_data.race_config.name} 計算 chip_time_seconds")

        def extract_chip_time(row):
            """從 raw_record 提取晶片時間"""
            try:
                raw_record = row.get('raw_record')
                if not raw_record or 'cp' not in raw_record:
                    return None

                cp = raw_record['cp']

                # 尋找 FINISH 檢查點
                for key in ['11', '99', '4', 'finish', 'FINISH']:
                    if key in cp:
                        checkpoint = cp[key]
                        if checkpoint.get('CPName') == 'FINISH' or key in ['finish', 'FINISH']:
                            chip_time = checkpoint.get('chip_time')
                            if chip_time is not None:
                                return float(chip_time)

                # 如果沒有標準的 FINISH 檢查點，找最後一個檢查點
                max_key = max(
                    (k for k in cp.keys() if k not in ['-1', '0']),
                    key=lambda x: int(x) if x.isdigit() else 0,
                    default=None
                )
                if max_key and 'chip_time' in cp[max_key]:
                    return float(cp[max_key]['chip_time'])

                return None
            except (KeyError, TypeError, ValueError):
                return None

        df['chip_time_seconds'] = df.apply(extract_chip_time, axis=1)
        race_data.df = df

        valid_count = df['chip_time_seconds'].notna().sum()
        logger.info(f"成功提取 {valid_count}/{len(df)} 筆晶片時間")

    def setup_chart_style(self, context: MultiRaceContext) -> None:
        """
        設置圖表樣式和中文字型

        注意：必須先設定 style，再設定字型，否則 style 會覆蓋字型設定

        Args:
            context: 多賽事上下文
        """
        import matplotlib.pyplot as plt

        # 先設定樣式（會影響字型設定）
        plt.style.use('seaborn-v0_8-whitegrid')

        # 再設定中文字型（覆蓋 style 的字型設定）
        context.use_chinese = setup_chinese_font()
