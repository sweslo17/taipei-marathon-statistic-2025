"""
配速穩定度計算處理器
Stability Calculator Processor
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from loguru import logger

from ...core.base_processor import BaseProcessor
from ...core.context import AnalysisContext


class StabilityCalculatorProcessor(BaseProcessor):
    """計算配速穩定度（RMSE of Residuals）"""

    name = "StabilityCalculator"
    description = "計算前半程配速穩定度並分組"

    def __init__(self, n_groups: int = 5):
        self.n_groups = n_groups

    def process(self, context: AnalysisContext) -> AnalysisContext:
        logger.info("計算配速穩定度...")

        df = context.df
        if df is None:
            logger.warning("DataFrame 為空，跳過穩定度計算")
            return context

        # 計算前半程穩定度
        df = self._calculate_first_half_stability(df)

        # 建立穩定度分組
        df = self._create_stability_groups(df)

        context.df = df
        return context

    def _calculate_first_half_stability(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        計算前半程穩定度 (RMSE of Residuals)

        方法:
        1. 取前 4 段配速 (5k, 10k, 15k, 20k)
        2. 擬合線性回歸
        3. 計算殘差的 RMSE

        這個指標代表「紀律性」- 跑者是否嚴格執行配速策略
        即使是完美的負配速 (linear speedup) 也會被視為「穩定」
        """
        pace_columns = ['pace_seg_1', 'pace_seg_2', 'pace_seg_3', 'pace_seg_4']
        x_values = np.array([2.5, 7.5, 12.5, 17.5])  # Segment midpoints (km)

        # 檢查必要的欄位是否存在
        missing_cols = [col for col in pace_columns if col not in df.columns]
        if missing_cols:
            logger.warning(f"缺少配速欄位: {missing_cols}，跳過穩定度計算")
            df['stability_rmse'] = np.nan
            df['regression_slope'] = np.nan
            return df

        stability_scores = []
        regression_slopes = []

        for idx, row in df.iterrows():
            paces = [row.get(col) for col in pace_columns]

            # 檢查資料有效性
            if any(pd.isna(p) or p <= 0 or p > 1000 for p in paces):
                stability_scores.append(np.nan)
                regression_slopes.append(np.nan)
                continue

            y_values = np.array(paces)

            # 擬合線性回歸
            X = x_values.reshape(-1, 1)
            model = LinearRegression()
            model.fit(X, y_values)

            # 計算預測值
            y_predicted = model.predict(X)

            # 計算殘差和 RMSE
            residuals = y_values - y_predicted
            rmse = float(np.sqrt(np.mean(residuals ** 2)))

            stability_scores.append(rmse)
            regression_slopes.append(float(model.coef_[0]))

        df['stability_rmse'] = stability_scores
        df['regression_slope'] = regression_slopes

        # 記錄統計
        valid_scores = [s for s in stability_scores if not np.isnan(s)]
        if valid_scores:
            logger.info(
                f"穩定度 RMSE 統計: 平均={np.mean(valid_scores):.2f}, "
                f"中位數={np.median(valid_scores):.2f}, "
                f"標準差={np.std(valid_scores):.2f}"
            )

        return df

    def _create_stability_groups(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        將跑者按穩定度分成 n 個等級
        Level 1: 執行最精準 (最低 RMSE)
        Level n: 執行最混亂 (最高 RMSE)
        """
        logger.info(f"建立 {self.n_groups} 個穩定度分組...")

        if 'stability_rmse' not in df.columns:
            df['stability_level'] = np.nan
            df['stability_label'] = None
            return df

        # 過濾有效的穩定度分數
        valid_mask = ~df['stability_rmse'].isna() & (df['stability_rmse'] > 0)

        # 建立基於分位數的分組
        df['stability_level'] = np.nan

        if valid_mask.sum() == 0:
            logger.warning("沒有有效的穩定度資料")
            df['stability_label'] = None
            return df

        quantiles = df.loc[valid_mask, 'stability_rmse'].quantile(
            [i / self.n_groups for i in range(self.n_groups + 1)]
        ).values

        for i in range(self.n_groups):
            lower = quantiles[i]
            upper = quantiles[i + 1]

            if i == self.n_groups - 1:
                # 最後一組包含上界
                mask = valid_mask & (df['stability_rmse'] >= lower) & (df['stability_rmse'] <= upper)
            else:
                mask = valid_mask & (df['stability_rmse'] >= lower) & (df['stability_rmse'] < upper)

            df.loc[mask, 'stability_level'] = i + 1

        # 建立標籤
        level_labels = {
            1: 'Level 1 (執行最精準)',
            2: 'Level 2',
            3: 'Level 3',
            4: 'Level 4',
            5: 'Level 5 (執行最混亂)'
        }
        df['stability_label'] = df['stability_level'].map(level_labels)

        logger.info("穩定度分組完成")
        return df
