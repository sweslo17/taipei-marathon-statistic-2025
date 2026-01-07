"""
檢查點解析處理器
Checkpoint Parser Processor
"""

import pandas as pd
import numpy as np
from loguru import logger

from ...core.base_processor import BaseProcessor
from ...core.context import AnalysisContext
from ...utils.checkpoint_utils import CP_ORDER, CP_MAPPING, CP_DISTANCES


class CheckpointParserProcessor(BaseProcessor):
    """解析檢查點時間（含感應中斷偵測）"""

    name = "CheckpointParser"
    description = "解析各檢查點時間並處理感應中斷"

    def process(self, context: AnalysisContext) -> AnalysisContext:
        logger.info("開始解析檢查點時間...")

        df = context.df
        if df is None:
            logger.warning("DataFrame 為空，跳過檢查點解析")
            return context

        # 解析每筆資料的檢查點時間
        gap_count = 0

        for idx, row in df.iterrows():
            raw_record = row.get('raw_record', {})
            if not isinstance(raw_record, dict):
                continue

            valid_checkpoints = self._extract_checkpoint_times_with_gap_detection(raw_record)

            # 檢查是否有感應中斷
            all_checkpoints = raw_record.get('cp', {})
            original_count = sum(
                1 for cp_id in CP_ORDER
                if all_checkpoints.get(cp_id, {}).get('chip_time', 0) > 0
            )
            if len(valid_checkpoints) < original_count:
                gap_count += 1

            # 儲存檢查點時間
            for cp_id, cp_name in CP_MAPPING.items():
                chip_time = valid_checkpoints.get(cp_id)
                df.at[idx, f'cp_{cp_name}_seconds'] = chip_time

            # 計算最後有效距離
            last_valid_distance = self._calculate_last_valid_distance(df.loc[idx])
            df.at[idx, 'last_valid_distance'] = last_valid_distance

        # 計算分段配速
        df = self._calculate_segment_paces(df)

        # 計算半馬時間和後半程時間
        df = self._calculate_half_times(df)

        context.df = df
        logger.info(f"檢查點解析完成，偵測到 {gap_count} 筆感應中斷資料")

        return context

    def _extract_checkpoint_times_with_gap_detection(self, raw_record: dict) -> dict:
        """
        提取 checkpoint 時間，並處理感應中斷問題

        規則：如果某個感應點中斷（無資料），後續出現的感應點視為感應錯誤，
        應該以中斷前的最後一個感應點為最終有效感應點。
        """
        if not raw_record or 'cp' not in raw_record:
            return {}

        checkpoints = raw_record.get('cp', {})
        result = {}
        gap_detected = False
        last_valid_cp_id = None

        for cp_id in CP_ORDER:
            cp_data = checkpoints.get(cp_id, {})
            chip_time = cp_data.get('chip_time')

            if chip_time is not None and chip_time > 0:
                if gap_detected:
                    # 已經偵測到中斷，後續感應視為錯誤
                    continue
                result[cp_id] = float(chip_time)
                last_valid_cp_id = cp_id
            else:
                # 偵測到中斷
                if last_valid_cp_id is not None:
                    gap_detected = True

        return result

    def _calculate_last_valid_distance(self, row: pd.Series) -> float:
        """計算最後有效的檢查點距離"""
        last_valid_distance = 0

        for cp_name, distance in CP_DISTANCES.items():
            col_name = f'cp_{cp_name}_seconds'
            if col_name in row and pd.notna(row[col_name]):
                last_valid_distance = distance

        return last_valid_distance

    def _calculate_segment_paces(self, df: pd.DataFrame) -> pd.DataFrame:
        """計算每段配速（秒/公里）"""
        logger.info("計算分段配速...")

        # 分段定義: (起始, 終點, 距離)
        segments = [
            (None, '5k', 5),
            ('5k', '10k', 5),
            ('10k', '15k', 5),
            ('15k', '20k', 5),
        ]

        for i, (start_cp, end_cp, distance) in enumerate(segments):
            seg_name = f'pace_seg_{i + 1}'

            if start_cp is None:
                start_col = None
            else:
                start_col = f'cp_{start_cp}_seconds'

            end_col = f'cp_{end_cp}_seconds'

            paces = []
            for idx, row in df.iterrows():
                end_time = row.get(end_col)
                start_time = row.get(start_col, 0) if start_col else 0

                if pd.notna(end_time) and end_time > 0:
                    if start_col is None or (pd.notna(start_time) and start_time >= 0):
                        segment_time = end_time - (start_time if start_time else 0)
                        pace = segment_time / distance  # 秒/公里
                        paces.append(pace)
                    else:
                        paces.append(np.nan)
                else:
                    paces.append(np.nan)

            df[seg_name] = paces

        # 計算 30-40k 配速（用於掉速分析）
        if 'cp_30k_seconds' in df.columns and 'cp_40k_seconds' in df.columns:
            df['pace_30_40k'] = (df['cp_40k_seconds'] - df['cp_30k_seconds']) / 10

        return df

    def _calculate_half_times(self, df: pd.DataFrame) -> pd.DataFrame:
        """計算半馬時間和後半程時間"""
        if 'cp_21k_seconds' in df.columns:
            df['half_marathon_time'] = df['cp_21k_seconds']

        if 'cp_21k_seconds' in df.columns and 'cp_finish_seconds' in df.columns:
            df['second_half_time'] = df['cp_finish_seconds'] - df['cp_21k_seconds']

        # 計算配速衰退比率
        if 'half_marathon_time' in df.columns and 'half_marathon_time' in df.columns:
            df['half_marathon_pace'] = df['half_marathon_time'] / 21.097
            if 'pace_30_40k' in df.columns:
                df['pace_decay_ratio'] = df['pace_30_40k'] / df['half_marathon_pace']

        return df
