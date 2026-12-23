"""
資料載入處理器
"""

import json
import re
from pathlib import Path

import pandas as pd

from ...core.base_processor import BaseProcessor
from ...core.context import AnalysisContext
from ...utils.chart_utils import setup_chinese_font
from ...utils.checkpoint_utils import normalize_chip_times


class DataLoaderProcessor(BaseProcessor):
    """資料載入處理器"""

    name = "DataLoader"
    description = "載入並處理馬拉松成績資料"

    def __init__(self, include_dnf: bool = False):
        """
        初始化資料載入器

        Args:
            include_dnf: 是否包含 DNF 資料（用於風險分析）
        """
        self.include_dnf = include_dnf

    @staticmethod
    def _parse_time_str(time_str: str) -> float | None:
        """
        將 HH:MM:SS 格式轉換為秒數

        Args:
            time_str: 時間字串，如 "02:40:40"

        Returns:
            秒數，或 None（如果無法解析）
        """
        if not time_str:
            return None
        try:
            parts = time_str.split(":")
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        except (ValueError, IndexError):
            return None

    def process(self, context: AnalysisContext) -> AnalysisContext:
        # 設定中文字型
        context.use_chinese = setup_chinese_font()

        # 確保輸出目錄存在
        context.ensure_output_dirs()

        # 載入資料
        data_path = context.base_dir / context.race_config.data_file
        print(f"載入資料: {data_path}")

        df = self._load_data(data_path)
        print(f"有效資料筆數: {len(df):,}")
        print(f"統計範圍: {context.race_config.time_range_str}, "
              f"每 {context.race_config.bin_size_minutes} 分鐘一區間")

        # 提取特徵
        df = self._extract_features(df)

        context.df = df
        return context

    def _load_data(self, filepath: Path) -> pd.DataFrame:
        """讀取並解析 JSONL 資料檔案"""
        records = []
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line.strip())
                # 處理完賽時間：優先使用 chip_time_seconds，否則解析 net_time_str
                chip_time = data.get('chip_time_seconds')
                if chip_time is None:
                    chip_time = self._parse_time_str(data.get('net_time_str'))
                # 處理跑團欄位：將 "None" 字串轉為 None
                team = data.get('team')
                if team == 'None' or team == '':
                    team = None
                records.append({
                    'url': data.get('url'),  # 用於去重
                    'bib': data.get('bib'),  # 號碼布，用於去重
                    'name': data.get('name'),
                    'gender': data.get('gender'),
                    'category': data.get('category'),
                    'country': data.get('country', 'TW'),
                    'chip_time_seconds': chip_time,
                    'team': team,  # 跑團名稱
                    # 狀態欄位
                    'is_dnf': data.get('is_dnf', False),
                    'finish_status': data.get('finish_status', 'UNKNOWN'),
                    'has_timing_anomaly': data.get('has_timing_anomaly', False),
                    'last_valid_checkpoint': data.get('last_valid_checkpoint'),
                    'last_valid_distance': data.get('last_valid_distance'),
                    # 分段資料（用於痛苦指數分析）
                    'raw_record': normalize_chip_times(data.get('raw_record')),
                })

        df = pd.DataFrame(records)

        # 去除重複資料（優先使用 url，若無則使用 bib）
        original_count = len(df)
        if 'url' in df.columns and df['url'].notna().any():
            df = df.drop_duplicates(subset=['url'], keep='last')
        elif 'bib' in df.columns and df['bib'].notna().any():
            df = df.drop_duplicates(subset=['bib'], keep='last')

        duplicates_removed = original_count - len(df)
        if duplicates_removed > 0:
            print(f"  [去重] 移除 {duplicates_removed:,} 筆重複資料")

        # 過濾無效資料（DNF、異常、無效時間）
        # 注意: include_dnf=True 時，保留 DNF 資料供風險分析使用
        df = self._filter_data(
            df,
            exclude_dnf=not self.include_dnf,
            exclude_anomaly=True,
            require_valid_time=not self.include_dnf,
        )

        return df

    def _filter_data(
        self,
        df: pd.DataFrame,
        exclude_dnf: bool = True,
        exclude_anomaly: bool = True,
        require_valid_time: bool = True
    ) -> pd.DataFrame:
        """
        過濾資料

        Args:
            df: 原始 DataFrame
            exclude_dnf: 是否排除 DNF 選手 (預設: True)
            exclude_anomaly: 是否排除有計時異常的選手 (預設: True)
            require_valid_time: 是否要求有效的完賽時間 (預設: True)

        Returns:
            過濾後的 DataFrame
        """
        filtered = df.copy()
        original_count = len(filtered)

        # 排除 DNF 選手
        if exclude_dnf:
            filtered = filtered[filtered['is_dnf'] != True]

        # 排除計時異常選手
        if exclude_anomaly:
            filtered = filtered[filtered['has_timing_anomaly'] != True]

        # 要求有效的完賽時間
        if require_valid_time:
            filtered = filtered[
                filtered['chip_time_seconds'].notna() &
                (filtered['chip_time_seconds'] > 0)
            ]

        filtered_count = len(filtered)
        excluded_count = original_count - filtered_count

        if excluded_count > 0:
            print(f"  [過濾] 排除 {excluded_count:,} 筆資料 (DNF/異常/無效時間)")

        return filtered

    def _extract_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """提取特徵欄位"""
        df = df.copy()
        df['age_group'] = df['category'].apply(self._extract_age_group)
        return df

    @staticmethod
    def _extract_age_group(category: str) -> str:
        """從 category 中提取年齡組"""
        if pd.isna(category):
            return 'Unknown'

        # 匹配年齡組模式如 "男30-39歲", "女20-29歲"
        match = re.search(r'(\d{2}-\d{2}歲)', category)
        if match:
            return match.group(1)

        # 匹配年齡組模式如 "男60歲+", "女60歲+"
        match = re.search(r'(\d{2}歲\+)', category)
        if match:
            return match.group(1)

        # 匹配年齡組模式如 "男19歲-", "女19歲-"（19歲以下）
        match = re.search(r'(\d{2}歲-)', category)
        if match:
            return match.group(1)

        # 視障選手
        if '視障選手' in category:
            return '視障選手'

        # 國際選手
        if '國際選手' in category:
            return 'International'

        return 'Other'
