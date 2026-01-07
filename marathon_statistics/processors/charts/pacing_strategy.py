"""
配速策略分析處理器 (Pacing Strategy Analysis Processor)

分析跑者配速模式：
- 線性回歸分析標準化配速向量
- K-Means 聚類識別配速策略類型
- 多元回歸分析成績預測因子
"""

from pathlib import Path
from typing import Optional

from loguru import logger
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

from ...core.context import AnalysisContext


def hours_to_hhmm(hours: float) -> str:
    """將小時數轉換為 HH:MM 格式"""
    total_minutes = int(hours * 60)
    h = total_minutes // 60
    m = total_minutes % 60
    return f"{h}:{m:02d}"


def make_hhmm_formatter():
    """建立 Y 軸 HH:MM 格式化器"""
    return mticker.FuncFormatter(lambda x, pos: hours_to_hhmm(x))


from ...utils.chart_utils import FontSizes
from ...utils.pacing_utils import (
    SEGMENTS,
    FINISH_GROUPS,
    get_finish_group,
    extract_segment_times,
    calculate_segment_paces,
    is_valid_pace,
    calculate_segment_midpoints,
    normalize_paces,
    fit_linear_regression,
    calculate_rmse,
    calculate_crossover_point,
    perform_kmeans_clustering,
    perform_multiple_regression,
    fit_quadratic_kickpoint,
)
from ...models.pacing_strategy import (
    RunnerPacingFeatures,
    FinishGroupStats,
    ClusterProfile,
    RegressionCoefficients,
    PacingStrategyResults,
)
from .base_chart import BaseChartProcessor


class PacingStrategyProcessor(BaseChartProcessor):
    """
    配速策略分析處理器

    分析跑者配速模式以了解：
    1. 策略光譜：配速斜率與成績的相關性
    2. 最佳發力點：負配速跑者的最佳加速時機
    3. 配速剖面：K-Means 聚類識別配速策略類型
    4. 成績預測因子：斜率與穩定度對完賽時間的影響
    """

    name = "PacingStrategy"
    description = "配速策略分析 (Pacing Strategy Analysis)"
    filename = "pacing_strategy_spectrum.png"

    # 圖表檔名
    spectrum_filename = "pacing_strategy_spectrum.png"
    stability_filename = "pacing_stability_spectrum.png"  # 新增：穩定度 vs 完賽時間
    kickpoint_filename = "pacing_kickpoint_optimization.png"
    profiles_filename = "pacing_profiles_spaghetti.png"
    coefficients_filename = "pacing_coefficients_comparison.png"
    # 新增：更直觀的圖表
    boxplot_filename = "pacing_strategy_boxplot.png"
    heatmap_filename = "pacing_strategy_heatmap.png"
    layered_filename = "pacing_strategy_by_level.png"

    # 聚類設定
    N_CLUSTERS = 4

    # 聚類顏色
    CLUSTER_COLORS = ['#E91E63', '#2196F3', '#4CAF50', '#FF9800']

    # 配速策略判定標準（基於斜率閾值）
    # slope < -threshold: 負配速
    # -threshold <= slope <= threshold: 均速
    # slope > threshold: 正配速
    SLOPE_THRESHOLD = 0.001  # 斜率閾值

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        """主入口：生成圖表"""
        df = context.df
        use_chinese = context.use_chinese

        logger.info("開始配速策略分析...")

        # 第一階段：資料前處理與特徵工程
        runner_features = self._extract_all_features(df)

        if len(runner_features) < 100:
            logger.warning(f"資料不足以進行分析：{len(runner_features)} 位跑者")
            return None

        logger.info(f"已提取 {len(runner_features)} 位跑者的特徵")

        # 第二階段：建立分析結果
        results = self._build_analysis_results(runner_features)

        # 儲存統計資料
        context.set_statistic('pacing_strategy', results.to_dict())

        # 第三階段：生成圖表
        chart1_path = self._generate_spectrum_chart(runner_features, context)
        chart1b_path = self._generate_stability_chart(runner_features, context)  # 新增
        chart2_path = self._generate_kickpoint_chart(runner_features, results, context)
        chart3_path = self._generate_profiles_chart(runner_features, results, context)
        chart4_path = self._generate_coefficients_chart(results, context)

        # 新增：更直觀的圖表
        chart5_path = self._generate_boxplot_chart(runner_features, context)
        chart6_path = self._generate_heatmap_chart(runner_features, context)
        chart7_path = self._generate_layered_chart(runner_features, context)

        # 第四階段：輸出報告
        self._print_report(results, use_chinese)

        return chart5_path  # 返回箱型圖作為主要圖表

    def _extract_all_features(self, df: pd.DataFrame) -> list[RunnerPacingFeatures]:
        """第一階段：為所有有效跑者提取配速特徵"""
        segment_midpoints = calculate_segment_midpoints()
        features_list = []
        excluded_count = 0

        for _, row in df.iterrows():
            # 過濾：僅 FINISHED 狀態
            if row.get('finish_status') != 'FINISHED':
                excluded_count += 1
                continue

            finish_time = row.get('chip_time_seconds')
            if pd.isna(finish_time) or finish_time <= 0:
                excluded_count += 1
                continue

            raw_record = row.get('raw_record', {})
            segment_data = extract_segment_times(raw_record)

            if segment_data is None:
                excluded_count += 1
                continue

            # 計算分段配速
            segment_paces = calculate_segment_paces(segment_data)

            # 過濾：排除異常配速
            if not all(is_valid_pace(p) for p in segment_paces):
                excluded_count += 1
                continue

            # 計算平均配速
            mean_pace = finish_time / 42.195

            # 標準化配速
            normalized_paces = normalize_paces(segment_paces, mean_pace)

            # 擬合線性回歸
            x = np.array(segment_midpoints)
            y = np.array(normalized_paces)
            slope, intercept, r_squared = fit_linear_regression(x, y)

            # 計算 RMSE（穩定度）
            rmse = calculate_rmse(x, y, slope, intercept)

            # 計算交點
            crossover = calculate_crossover_point(slope, intercept)

            # 判斷配速策略類型（基於斜率閾值）
            is_negative = slope < -self.SLOPE_THRESHOLD

            # 建立特徵物件
            features = RunnerPacingFeatures(
                bib=str(row.get('bib', '')),
                finish_time_seconds=finish_time,
                finish_group=get_finish_group(finish_time),
                segment_paces=segment_paces,
                segment_midpoints=segment_midpoints,
                mean_pace=mean_pace,
                normalized_paces=normalized_paces,
                slope=slope,
                intercept=intercept,
                r_squared=r_squared,
                rmse=rmse,
                crossover_point=crossover,
                is_negative_splitter=is_negative,
            )

            features_list.append(features)

        logger.info(f"排除 {excluded_count} 位跑者（資料無效或異常）")
        return features_list

    def _build_analysis_results(
        self,
        features: list[RunnerPacingFeatures]
    ) -> PacingStrategyResults:
        """建立完整分析結果"""

        # 群體統計
        group_stats = self._calculate_group_stats(features)

        # 聚類分析
        np_matrix = np.array([f.normalized_paces for f in features])
        labels, centroids = perform_kmeans_clustering(np_matrix, self.N_CLUSTERS)

        # 指派聚類標籤
        for i, f in enumerate(features):
            f.cluster_label = int(labels[i])

        # 建立聚類剖面
        cluster_profiles = self._build_cluster_profiles(features, centroids, labels)

        # 多元回歸
        y = np.array([f.finish_time_seconds for f in features])
        slope_abs = np.array([abs(f.slope) for f in features])
        rmse_arr = np.array([f.rmse for f in features])

        reg_results = perform_multiple_regression(y, slope_abs, rmse_arr)
        regression_coeffs = RegressionCoefficients(**reg_results)

        # 最佳啟動點分析（僅針對負配速跑者）
        negative_splitters = [
            f for f in features
            if f.is_negative_splitter and f.crossover_point
        ]
        optimal_kickpoint = None
        quadratic_fit = None

        if len(negative_splitters) >= 30:
            crossovers = np.array([f.crossover_point for f in negative_splitters])
            times = np.array([f.finish_time_seconds for f in negative_splitters])
            coeffs, optimal_km = fit_quadratic_kickpoint(crossovers, times)
            optimal_kickpoint = optimal_km
            quadratic_fit = tuple(coeffs)

        return PacingStrategyResults(
            runner_features=features,
            finish_group_stats=group_stats,
            cluster_profiles=cluster_profiles,
            regression_coefficients=regression_coeffs,
            optimal_kickpoint_km=optimal_kickpoint,
            kickpoint_quadratic_fit=quadratic_fit,
            total_analyzed=len(features),
            excluded_count=0,
            negative_splitter_count=len(negative_splitters),
        )

    def _calculate_group_stats(
        self,
        features: list[RunnerPacingFeatures]
    ) -> dict[str, FinishGroupStats]:
        """計算各完賽時間群體統計"""
        stats = {}

        for group_name in FINISH_GROUPS.keys():
            group_features = [f for f in features if f.finish_group == group_name]

            if len(group_features) < 10:
                continue

            slopes = [f.slope for f in group_features]
            rmses = [f.rmse for f in group_features]
            neg_count = sum(1 for f in group_features if f.is_negative_splitter)
            crossovers = [
                f.crossover_point for f in group_features
                if f.crossover_point is not None
            ]

            stats[group_name] = FinishGroupStats(
                group_name=group_name,
                count=len(group_features),
                mean_slope=float(np.mean(slopes)),
                std_slope=float(np.std(slopes)),
                mean_rmse=float(np.mean(rmses)),
                std_rmse=float(np.std(rmses)),
                negative_split_ratio=neg_count / len(group_features),
                avg_crossover_point=float(np.mean(crossovers)) if crossovers else None,
            )

        return stats

    def _build_cluster_profiles(
        self,
        features: list[RunnerPacingFeatures],
        centroids: np.ndarray,
        labels: np.ndarray
    ) -> list[ClusterProfile]:
        """建立各聚類的描述性剖面"""
        profiles = []

        # 分析每個中心以確定描述
        descriptions = self._classify_centroids(centroids)

        for i in range(self.N_CLUSTERS):
            cluster_members = [f for f in features if f.cluster_label == i]
            if cluster_members:
                mean_time = np.mean([f.finish_time_seconds for f in cluster_members])
            else:
                mean_time = 0.0

            profiles.append(ClusterProfile(
                cluster_id=i,
                centroid=centroids[i],
                count=len(cluster_members),
                description=descriptions[i],
                mean_finish_time=mean_time,
                color=self.CLUSTER_COLORS[i],
            ))

        return profiles

    def _classify_centroids(self, centroids: np.ndarray) -> list[str]:
        """根據中心形狀分類每個聚類"""
        descriptions = []

        for centroid in centroids:
            # 計算前後半程差異（趨勢）
            first_half_mean = np.mean(centroid[:len(centroid)//2])
            second_half_mean = np.mean(centroid[len(centroid)//2:])
            trend = second_half_mean - first_half_mean
            std = np.std(centroid)

            # 調整後的閾值（基於實際 NP 數據範圍）
            # trend > 0: 後半程較慢（正配速）
            # trend < 0: 後半程較快（負配速）
            if trend > 0.18:
                desc = "大爆掉 (Massive Blow Up)"
            elif trend > 0.14:
                desc = "嚴重爆掉 (Severe Blow Up)"
            elif trend > 0.10:
                desc = "爆掉型 (Blow Up)"
            elif trend > 0.05:
                desc = "正配速 (Positive Split)"
            elif trend > 0.02:
                desc = "輕微正配 (Mild Positive)"
            elif trend < -0.10:
                desc = "負配速 (Negative Split)"
            elif trend < -0.05:
                desc = "輕微負配 (Mild Negative)"
            elif trend < -0.02:
                desc = "微幅負配 (Slight Negative)"
            else:
                # 趨勢接近 0，檢查穩定度
                if std > 0.05:
                    desc = "變速型 (Variable)"
                else:
                    desc = "均速型 (Even Pace)"

            descriptions.append(desc)

        return descriptions

    # ===== 圖表生成方法 =====

    def _generate_spectrum_chart(
        self,
        features: list[RunnerPacingFeatures],
        context: AnalysisContext
    ) -> Path:
        """圖表 1：策略光譜圖（斜率 vs 完賽時間，顏色=RMSE，含回歸線）"""
        use_chinese = context.use_chinese

        fig, ax = plt.subplots(figsize=(12, 8))

        slopes = np.array([f.slope for f in features])
        times = np.array([f.finish_time_seconds / 3600 for f in features])  # 轉換為小時
        rmses = [f.rmse for f in features]

        scatter = ax.scatter(
            slopes, times,
            c=rmses,
            cmap='RdYlGn_r',  # 紅=高 RMSE（差），綠=低 RMSE（好）
            alpha=0.6,
            s=20,
            edgecolors='none'
        )

        # 加入色條
        cbar = plt.colorbar(scatter, ax=ax)
        cbar.set_label(
            '執行穩定度 (RMSE)' if use_chinese else 'Execution Stability (RMSE)',
            fontsize=FontSizes.AXIS_LABEL
        )

        # 計算回歸線與相關係數
        correlation = np.corrcoef(slopes, times)[0, 1]
        slope_reg, intercept_reg = np.polyfit(slopes, times, 1)

        # 繪製回歸線
        x_line = np.linspace(slopes.min(), slopes.max(), 100)
        y_line = slope_reg * x_line + intercept_reg
        ax.plot(
            x_line, y_line, 'b-', linewidth=2.5, alpha=0.8,
            label=f'回歸線 (r = {correlation:.3f})' if use_chinese
                  else f'Regression (r = {correlation:.3f})'
        )

        # 在 slope=0 處加入垂直線
        ax.axvline(
            0, color='red', linestyle='--', linewidth=2, alpha=0.7,
            label='Slope = 0 (均速線)' if use_chinese else 'Slope = 0 (Even Pace)'
        )

        # 加入策略分界線
        ax.axvline(
            -self.SLOPE_THRESHOLD, color='green', linestyle=':', linewidth=1.5, alpha=0.6,
            label=f'負配速閾值 ({-self.SLOPE_THRESHOLD})' if use_chinese
                  else f'Negative Split ({-self.SLOPE_THRESHOLD})'
        )
        ax.axvline(
            self.SLOPE_THRESHOLD, color='orange', linestyle=':', linewidth=1.5, alpha=0.6,
            label=f'正配速閾值 ({self.SLOPE_THRESHOLD})' if use_chinese
                  else f'Positive Split ({self.SLOPE_THRESHOLD})'
        )

        # 標籤和標題
        if use_chinese:
            ax.set_xlabel(
                '配速斜率 (Slope)\n← 負配速 | 正配速 →',
                fontsize=FontSizes.AXIS_LABEL
            )
            ax.set_ylabel('完賽時間 (小時)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'配速策略光譜圖\n(斜率 vs 完賽時間, 相關係數 r = {correlation:.3f})',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )
        else:
            ax.set_xlabel(
                'Pacing Slope\n← Negative Split | Positive Split →',
                fontsize=FontSizes.AXIS_LABEL
            )
            ax.set_ylabel('Finish Time (hours)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'Pacing Strategy Spectrum\n(Slope vs Finish Time, r = {correlation:.3f})',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )

        ax.legend(fontsize=FontSizes.LEGEND, loc='upper right')
        ax.grid(alpha=0.3)
        ax.tick_params(axis='both', labelsize=FontSizes.TICK_LABEL)
        ax.yaxis.set_major_formatter(make_hhmm_formatter())

        plt.tight_layout()

        output_path = context.chart_dir / self.spectrum_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)

        logger.info(f"已儲存策略光譜圖: {output_path}")
        return output_path

    def _generate_stability_chart(
        self,
        features: list[RunnerPacingFeatures],
        context: AnalysisContext
    ) -> Path:
        """圖表 1b：執行穩定度光譜圖（RMSE vs 完賽時間，顏色=Slope）"""
        use_chinese = context.use_chinese

        fig, ax = plt.subplots(figsize=(12, 8))

        rmses = np.array([f.rmse for f in features])
        times = np.array([f.finish_time_seconds / 3600 for f in features])  # 轉換為小時
        slopes = np.array([f.slope for f in features])

        scatter = ax.scatter(
            rmses, times,
            c=slopes,
            cmap='RdYlGn_r',  # 紅=高 slope（正配速），綠=低 slope（負配速）
            alpha=0.6,
            s=20,
            edgecolors='none',
            vmin=-0.01,
            vmax=0.01
        )

        # 加入色條
        cbar = plt.colorbar(scatter, ax=ax)
        cbar.set_label(
            '配速斜率 (Slope)' if use_chinese else 'Pacing Slope',
            fontsize=FontSizes.AXIS_LABEL
        )

        # 計算回歸線與相關係數
        correlation = np.corrcoef(rmses, times)[0, 1]
        slope_reg, intercept_reg = np.polyfit(rmses, times, 1)

        # 繪製回歸線
        x_line = np.linspace(rmses.min(), rmses.max(), 100)
        y_line = slope_reg * x_line + intercept_reg
        ax.plot(
            x_line, y_line, 'b-', linewidth=2.5, alpha=0.8,
            label=f'回歸線 (r = {correlation:.3f})' if use_chinese
                  else f'Regression (r = {correlation:.3f})'
        )

        # 標籤和標題
        if use_chinese:
            ax.set_xlabel(
                '執行穩定度 (RMSE)\n← 穩定 | 不穩定 →',
                fontsize=FontSizes.AXIS_LABEL
            )
            ax.set_ylabel('完賽時間 (小時)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'執行穩定度光譜圖\n(RMSE vs 完賽時間, 相關係數 r = {correlation:.3f})',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )
        else:
            ax.set_xlabel(
                'Execution Stability (RMSE)\n← Stable | Unstable →',
                fontsize=FontSizes.AXIS_LABEL
            )
            ax.set_ylabel('Finish Time (hours)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'Execution Stability Spectrum\n(RMSE vs Finish Time, r = {correlation:.3f})',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )

        ax.legend(fontsize=FontSizes.LEGEND, loc='upper right')
        ax.grid(alpha=0.3)
        ax.tick_params(axis='both', labelsize=FontSizes.TICK_LABEL)
        ax.yaxis.set_major_formatter(make_hhmm_formatter())

        plt.tight_layout()

        output_path = context.chart_dir / self.stability_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)

        logger.info(f"已儲存執行穩定度光譜圖: {output_path}")
        return output_path

    def _generate_kickpoint_chart(
        self,
        features: list[RunnerPacingFeatures],
        results: PacingStrategyResults,
        context: AnalysisContext
    ) -> Optional[Path]:
        """圖表 2：最佳發力點曲線"""
        use_chinese = context.use_chinese

        # 取得有效交點的負配速跑者
        neg_splitters = [
            f for f in features
            if f.is_negative_splitter and f.crossover_point
        ]

        if len(neg_splitters) < 30:
            logger.warning("負配速跑者資料不足，跳過發力點分析")
            return None

        fig, ax = plt.subplots(figsize=(12, 8))

        crossovers = np.array([f.crossover_point for f in neg_splitters])
        times = np.array([f.finish_time_seconds / 3600 for f in neg_splitters])  # 小時

        # 散佈圖
        ax.scatter(
            crossovers, times, alpha=0.4, s=30, color='steelblue',
            label='負配速跑者' if use_chinese else 'Negative Splitters'
        )

        # 加入二次擬合線（如果有）
        if results.kickpoint_quadratic_fit:
            x_fit = np.linspace(min(crossovers), max(crossovers), 100)
            a, b, c = results.kickpoint_quadratic_fit
            y_fit = a * x_fit**2 + b * x_fit + c
            y_fit_hours = y_fit / 3600

            ax.plot(
                x_fit, y_fit_hours, 'r-', linewidth=2.5,
                label='二次擬合曲線' if use_chinese else 'Quadratic Fit'
            )

            # 標記最佳點
            if results.optimal_kickpoint_km:
                optimal_y = (
                    a * results.optimal_kickpoint_km**2 +
                    b * results.optimal_kickpoint_km + c
                )
                ax.axvline(
                    results.optimal_kickpoint_km, color='green',
                    linestyle='--', linewidth=2, alpha=0.8
                )
                ax.scatter(
                    [results.optimal_kickpoint_km], [optimal_y / 3600],
                    s=200, color='green', marker='*', zorder=5,
                    label=(
                        f'最佳啟動點: {results.optimal_kickpoint_km:.1f}K'
                        if use_chinese
                        else f'Optimal: {results.optimal_kickpoint_km:.1f}K'
                    )
                )

        if use_chinese:
            ax.set_xlabel('配速轉換點 (公里)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('完賽時間 (小時)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'最佳發力點分析 (負配速跑者 n={len(neg_splitters)})\n'
                '配速轉換點 vs 完賽時間',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )
        else:
            ax.set_xlabel('Crossover Point (km)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('Finish Time (hours)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'Optimal Kick-Point Analysis (n={len(neg_splitters)} Negative Splitters)',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )

        ax.legend(fontsize=FontSizes.LEGEND)
        ax.grid(alpha=0.3)
        ax.tick_params(axis='both', labelsize=FontSizes.TICK_LABEL)
        ax.yaxis.set_major_formatter(make_hhmm_formatter())

        plt.tight_layout()

        output_path = context.chart_dir / self.kickpoint_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)

        logger.info(f"已儲存發力點曲線圖: {output_path}")
        return output_path

    def _generate_profiles_chart(
        self,
        features: list[RunnerPacingFeatures],
        results: PacingStrategyResults,
        context: AnalysisContext
    ) -> Path:
        """圖表 3：配速類型麵條圖（聚類中心）"""
        use_chinese = context.use_chinese

        fig, ax = plt.subplots(figsize=(14, 8))

        # X 軸：距離標記
        x_labels = [seg['name'] for seg in SEGMENTS]
        x_positions = calculate_segment_midpoints()

        # 繪製聚類中心
        for profile in results.cluster_profiles:
            ax.plot(
                x_positions,
                profile.centroid,
                color=profile.color,
                linewidth=3,
                marker='o',
                markersize=8,
                label=f"{profile.description} (n={profile.count})"
            )

        # 在 y=1 處加入參考線（平均配速）
        ax.axhline(
            1.0, color='black', linestyle='--', linewidth=2, alpha=0.7,
            label='平均配速 (1.0)' if use_chinese else 'Mean Pace (1.0)'
        )

        # 設定 X 軸刻度
        ax.set_xticks(x_positions)
        ax.set_xticklabels(x_labels, rotation=45, ha='right',
                          fontsize=FontSizes.TICK_LABEL)

        if use_chinese:
            ax.set_xlabel('賽道分段', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('標準化配速 (Normalized Pace)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                '配速策略類型剖面圖 (K-Means聚類分析)\n'
                '值 >1 = 比平均慢, 值 <1 = 比平均快',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )
        else:
            ax.set_xlabel('Course Segment', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('Normalized Pace', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                'Pacer Profiles (K-Means Cluster Centroids)',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )

        ax.legend(fontsize=FontSizes.LEGEND, loc='upper left')
        ax.grid(alpha=0.3)
        ax.tick_params(axis='y', labelsize=FontSizes.TICK_LABEL)

        # 設定 Y 軸範圍
        ax.set_ylim(0.85, 1.20)

        plt.tight_layout()

        output_path = context.chart_dir / self.profiles_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)

        logger.info(f"已儲存配速剖面圖: {output_path}")
        return output_path

    def _generate_coefficients_chart(
        self,
        results: PacingStrategyResults,
        context: AnalysisContext
    ) -> Path:
        """圖表 4：標準化係數長條圖"""
        use_chinese = context.use_chinese

        fig, ax = plt.subplots(figsize=(10, 6))

        coeffs = results.regression_coefficients

        labels = [
            '|Slope| (配速變化幅度)' if use_chinese else '|Slope| (Pacing Change)',
            'RMSE (執行穩定度)' if use_chinese else 'RMSE (Execution Stability)'
        ]
        values = [coeffs.slope_coefficient, coeffs.rmse_coefficient]
        colors = ['#E91E63', '#2196F3']

        x_pos = np.arange(len(labels))
        bars = ax.bar(
            x_pos, values, color=colors, alpha=0.8,
            edgecolor='black', linewidth=0.5
        )

        # 加入數值標註
        for bar, val in zip(bars, values):
            height = bar.get_height()
            va = 'bottom' if height >= 0 else 'top'
            offset = 0.02 if height >= 0 else -0.02
            ax.annotate(
                f'{val:.3f}',
                xy=(bar.get_x() + bar.get_width() / 2, height + offset),
                ha='center', va=va,
                fontsize=FontSizes.ANNOTATION,
                fontweight='bold'
            )

        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=FontSizes.TICK_LABEL)
        ax.axhline(0, color='black', linewidth=1)

        if use_chinese:
            ax.set_ylabel('標準化迴歸係數', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'完賽時間預測因子比較\n'
                f'(多元線性迴歸, R²={coeffs.r_squared:.3f})',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )
        else:
            ax.set_ylabel('Standardized Coefficient', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                f'Finish Time Predictors Comparison\n'
                f'(Multiple Regression, R²={coeffs.r_squared:.3f})',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )

        ax.grid(axis='y', alpha=0.3)
        ax.tick_params(axis='y', labelsize=FontSizes.TICK_LABEL)

        # 加入顯著性標註
        slope_sig = '***' if coeffs.slope_p_value < 0.001 else (
            '**' if coeffs.slope_p_value < 0.01 else (
                '*' if coeffs.slope_p_value < 0.05 else ''
            )
        )
        rmse_sig = '***' if coeffs.rmse_p_value < 0.001 else (
            '**' if coeffs.rmse_p_value < 0.01 else (
                '*' if coeffs.rmse_p_value < 0.05 else ''
            )
        )
        sig_text = (
            f"|Slope| p={coeffs.slope_p_value:.4f} {slope_sig}\n"
            f"RMSE p={coeffs.rmse_p_value:.4f} {rmse_sig}"
        )
        ax.text(
            0.95, 0.95, sig_text, transform=ax.transAxes,
            fontsize=FontSizes.ANNOTATION, ha='right', va='top',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.8)
        )

        plt.tight_layout()

        output_path = context.chart_dir / self.coefficients_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)

        logger.info(f"已儲存係數比較圖: {output_path}")
        return output_path

    def _generate_boxplot_chart(
        self,
        features: list[RunnerPacingFeatures],
        context: AnalysisContext
    ) -> Path:
        """圖表 5：策略分組箱型圖（負配/均速/正配 vs 完賽時間）"""
        use_chinese = context.use_chinese

        fig, ax = plt.subplots(figsize=(12, 8))

        # 將跑者分為三組：負配速、均速、正配速
        # 使用統一的斜率閾值分類
        groups = {
            '負配速\n(Negative Split)': [],
            '均速\n(Even Pace)': [],
            '正配速\n(Positive Split)': [],
        }

        for f in features:
            time_hours = f.finish_time_seconds / 3600
            if f.slope < -self.SLOPE_THRESHOLD:
                groups['負配速\n(Negative Split)'].append(time_hours)
            elif f.slope > self.SLOPE_THRESHOLD:
                groups['正配速\n(Positive Split)'].append(time_hours)
            else:
                groups['均速\n(Even Pace)'].append(time_hours)

        # 準備箱型圖資料
        labels = list(groups.keys())
        data = [groups[label] for label in labels]
        counts = [len(d) for d in data]

        # 繪製箱型圖
        colors = ['#4CAF50', '#2196F3', '#FF9800']
        bp = ax.boxplot(data, patch_artist=True, labels=labels)

        for patch, color in zip(bp['boxes'], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)

        # 標記中位數和人數
        for i, (label, d, count) in enumerate(zip(labels, data, counts), 1):
            median = np.median(d)
            mean = np.mean(d)
            ax.annotate(
                f'n={count:,}\n中位數: {hours_to_hhmm(median)}\n平均: {hours_to_hhmm(mean)}',
                xy=(i, ax.get_ylim()[1] * 0.95),
                ha='center', va='top',
                fontsize=FontSizes.ANNOTATION,
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8)
            )

        if use_chinese:
            ax.set_ylabel('完賽時間 (小時)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                '配速策略與完賽時間關係\n'
                '(負配速 = 後半程加速 | 正配速 = 後半程減速)',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )
        else:
            ax.set_ylabel('Finish Time (hours)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                'Pacing Strategy vs Finish Time',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )

        ax.grid(axis='y', alpha=0.3)
        ax.tick_params(axis='both', labelsize=FontSizes.TICK_LABEL)
        ax.yaxis.set_major_formatter(make_hhmm_formatter())

        # 加入統計結論
        neg_median = np.median(groups['負配速\n(Negative Split)']) if groups['負配速\n(Negative Split)'] else 0
        even_median = np.median(groups['均速\n(Even Pace)']) if groups['均速\n(Even Pace)'] else 0
        pos_median = np.median(groups['正配速\n(Positive Split)']) if groups['正配速\n(Positive Split)'] else 0

        best_strategy = '負配速' if neg_median < even_median and neg_median < pos_median else (
            '均速' if even_median < pos_median else '正配速'
        )
        conclusion = f'結論：{best_strategy}跑者的中位數完賽時間最短'
        fig.text(0.5, 0.02, conclusion, ha='center', fontsize=FontSizes.ANNOTATION + 1,
                fontweight='bold', color='#333333')

        plt.tight_layout(rect=[0, 0.05, 1, 1])

        output_path = context.chart_dir / self.boxplot_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)

        logger.info(f"已儲存策略分組箱型圖: {output_path}")
        return output_path

    def _generate_heatmap_chart(
        self,
        features: list[RunnerPacingFeatures],
        context: AnalysisContext
    ) -> Path:
        """圖表 6：策略效益熱力圖（Slope × RMSE vs 完賽時間）"""
        import seaborn as sns
        use_chinese = context.use_chinese

        fig, ax = plt.subplots(figsize=(12, 10))

        # 準備資料
        slopes = np.array([f.slope for f in features])
        rmses = np.array([f.rmse for f in features])
        times = np.array([f.finish_time_seconds / 3600 for f in features])

        # 建立 2D 直方圖資料
        # Slope 分箱：從負到正
        slope_bins = np.linspace(np.percentile(slopes, 1), np.percentile(slopes, 99), 20)
        # RMSE 分箱：從低到高
        rmse_bins = np.linspace(np.percentile(rmses, 1), np.percentile(rmses, 99), 20)

        # 計算每個格子的平均完賽時間
        heatmap_data = np.full((len(rmse_bins)-1, len(slope_bins)-1), np.nan)
        heatmap_count = np.zeros((len(rmse_bins)-1, len(slope_bins)-1))

        for slope, rmse, time in zip(slopes, rmses, times):
            slope_idx = np.searchsorted(slope_bins, slope) - 1
            rmse_idx = np.searchsorted(rmse_bins, rmse) - 1

            if 0 <= slope_idx < len(slope_bins)-1 and 0 <= rmse_idx < len(rmse_bins)-1:
                if np.isnan(heatmap_data[rmse_idx, slope_idx]):
                    heatmap_data[rmse_idx, slope_idx] = time
                    heatmap_count[rmse_idx, slope_idx] = 1
                else:
                    n = heatmap_count[rmse_idx, slope_idx]
                    heatmap_data[rmse_idx, slope_idx] = (
                        heatmap_data[rmse_idx, slope_idx] * n + time
                    ) / (n + 1)
                    heatmap_count[rmse_idx, slope_idx] += 1

        # 繪製熱力圖
        im = ax.imshow(
            heatmap_data,
            aspect='auto',
            origin='lower',
            cmap='RdYlGn_r',  # 紅(慢)到綠(快)
            extent=[slope_bins[0], slope_bins[-1], rmse_bins[0], rmse_bins[-1]]
        )

        # 加入色條（使用 HH:MM 格式）
        cbar = plt.colorbar(im, ax=ax, format=mticker.FuncFormatter(lambda x, pos: hours_to_hhmm(x)))
        cbar.set_label(
            '平均完賽時間' if use_chinese else 'Avg Finish Time',
            fontsize=FontSizes.AXIS_LABEL
        )

        # 標記最佳區域（最短時間的區域）
        min_idx = np.unravel_index(np.nanargmin(heatmap_data), heatmap_data.shape)
        best_slope = (slope_bins[min_idx[1]] + slope_bins[min_idx[1]+1]) / 2
        best_rmse = (rmse_bins[min_idx[0]] + rmse_bins[min_idx[0]+1]) / 2
        best_time = heatmap_data[min_idx]

        ax.scatter([best_slope], [best_rmse], s=300, c='none', edgecolors='black',
                  linewidths=3, marker='o', zorder=5)
        ax.annotate(
            f'最佳區域\n{hours_to_hhmm(best_time)}',
            xy=(best_slope, best_rmse),
            xytext=(best_slope + 0.003, best_rmse + 0.02),
            fontsize=FontSizes.ANNOTATION,
            fontweight='bold',
            arrowprops=dict(arrowstyle='->', color='black'),
            bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.8)
        )

        # 加入垂直線標記 slope=0
        ax.axvline(0, color='white', linestyle='--', linewidth=2, alpha=0.8)

        if use_chinese:
            ax.set_xlabel('配速斜率 (Slope)\n← 負配速 | 正配速 →', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('執行穩定度 (RMSE)\n↓ 穩定 | 不穩定 ↑', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                '配速策略效益熱力圖\n(顏色越綠 = 成績越好)',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )
        else:
            ax.set_xlabel('Pacing Slope\n← Negative | Positive →', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('Execution Stability (RMSE)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title(
                'Pacing Strategy Efficiency Heatmap',
                fontsize=FontSizes.TITLE, fontweight='bold'
            )

        ax.tick_params(axis='both', labelsize=FontSizes.TICK_LABEL)

        plt.tight_layout()

        output_path = context.chart_dir / self.heatmap_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)

        logger.info(f"已儲存策略效益熱力圖: {output_path}")
        return output_path

    def _generate_layered_chart(
        self,
        features: list[RunnerPacingFeatures],
        context: AnalysisContext
    ) -> Path:
        """圖表 7：分層策略比較圖（各水平跑者的配速策略分布）"""
        use_chinese = context.use_chinese

        fig, axes = plt.subplots(2, 2, figsize=(14, 12))
        axes = axes.flatten()

        # 定義水平分層
        levels = [
            ('Sub 3 (精英)', 0, 180),
            ('3:00-3:30 (進階)', 180, 210),
            ('3:30-4:00 (中堅)', 210, 240),
            ('4:00+ (一般)', 240, float('inf')),
        ]

        colors = ['#E91E63', '#9C27B0', '#2196F3', '#4CAF50']

        for i, ((level_name, min_min, max_min), ax, color) in enumerate(zip(levels, axes, colors)):
            # 篩選該水平的跑者
            level_features = [
                f for f in features
                if min_min <= f.finish_time_seconds / 60 < max_min
            ]

            if not level_features:
                ax.text(0.5, 0.5, '資料不足', ha='center', va='center',
                       transform=ax.transAxes, fontsize=FontSizes.SUBTITLE)
                ax.set_title(level_name, fontsize=FontSizes.SUBTITLE, fontweight='bold')
                continue

            slopes = [f.slope for f in level_features]
            times = [f.finish_time_seconds / 3600 for f in level_features]  # 轉換為小時

            # 繪製散點圖
            ax.scatter(slopes, times, alpha=0.4, s=20, c=color, edgecolors='none')

            # 加入趨勢線
            z = np.polyfit(slopes, times, 1)
            p = np.poly1d(z)
            x_line = np.linspace(min(slopes), max(slopes), 100)
            ax.plot(x_line, p(x_line), 'r-', linewidth=2, label='趨勢線')

            # 加入垂直線 slope=0
            ax.axvline(0, color='gray', linestyle='--', linewidth=1.5, alpha=0.7)

            # 計算統計
            neg_count = sum(1 for s in slopes if s < -self.SLOPE_THRESHOLD)
            even_count = sum(1 for s in slopes if -self.SLOPE_THRESHOLD <= s <= self.SLOPE_THRESHOLD)
            pos_count = sum(1 for s in slopes if s > self.SLOPE_THRESHOLD)
            total = len(slopes)

            stats_text = (
                f'n={total:,}\n'
                f'負配: {neg_count} ({100*neg_count/total:.1f}%)\n'
                f'均速: {even_count} ({100*even_count/total:.1f}%)\n'
                f'正配: {pos_count} ({100*pos_count/total:.1f}%)'
            )
            ax.text(
                0.02, 0.98, stats_text,
                transform=ax.transAxes, ha='left', va='top',
                fontsize=FontSizes.ANNOTATION,
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.9)
            )

            ax.set_title(level_name, fontsize=FontSizes.SUBTITLE, fontweight='bold', color=color)
            ax.set_xlabel('配速斜率' if use_chinese else 'Slope', fontsize=FontSizes.AXIS_LABEL - 2)
            ax.set_ylabel('完賽時間' if use_chinese else 'Finish Time', fontsize=FontSizes.AXIS_LABEL - 2)
            ax.yaxis.set_major_formatter(make_hhmm_formatter())
            ax.grid(alpha=0.3)
            ax.tick_params(axis='both', labelsize=FontSizes.TICK_LABEL - 2)

        # 總標題
        fig.suptitle(
            '各水平跑者的配速策略分布\n(觀察：越快的跑者，負配速比例越高？)',
            fontsize=FontSizes.TITLE, fontweight='bold', y=1.02
        )

        plt.tight_layout()

        output_path = context.chart_dir / self.layered_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)

        logger.info(f"已儲存分層策略比較圖: {output_path}")
        return output_path

    def _print_report(
        self, results: PacingStrategyResults, use_chinese: bool
    ) -> None:
        """輸出分析報告"""
        print("\n" + "=" * 70)
        print("【配速策略分析 (Pacing Strategy Analysis)】" if use_chinese
              else "[Pacing Strategy Analysis]")
        print("=" * 70)

        print(f"\n📊 分析摘要:")
        print("-" * 50)
        print(f"  總分析人數: {results.total_analyzed:,}")
        print(
            f"  負配速跑者: {results.negative_splitter_count:,} "
            f"({100*results.negative_splitter_count/results.total_analyzed:.1f}%)"
        )

        print(f"\n📈 各完賽時間群體統計:")
        print("-" * 70)
        print(
            f"{'群體':<15} {'人數':>8} {'平均斜率':>12} "
            f"{'負配比例':>10} {'平均RMSE':>10}"
        )
        print("-" * 70)

        for group_name, stats in results.finish_group_stats.items():
            print(
                f"{group_name:<15} {stats.count:>8,} {stats.mean_slope:>12.4f} "
                f"{stats.negative_split_ratio*100:>9.1f}% {stats.mean_rmse:>10.4f}"
            )

        print(f"\n🎯 K-Means聚類分析 (K={self.N_CLUSTERS}):")
        print("-" * 50)
        for profile in results.cluster_profiles:
            avg_time_min = profile.mean_finish_time / 60
            print(f"  Cluster {profile.cluster_id}: {profile.description}")
            print(f"    人數: {profile.count:,}, 平均完賽: {avg_time_min:.0f}分鐘")

        print(f"\n📐 多元迴歸分析 (完賽時間 ~ |Slope| + RMSE):")
        print("-" * 50)
        coeffs = results.regression_coefficients
        print(f"  R² = {coeffs.r_squared:.4f}")
        print(
            f"  |Slope| 係數: {coeffs.slope_coefficient:.4f} "
            f"(p={coeffs.slope_p_value:.4f})"
        )
        print(
            f"  RMSE 係數: {coeffs.rmse_coefficient:.4f} "
            f"(p={coeffs.rmse_p_value:.4f})"
        )

        if results.optimal_kickpoint_km:
            print(f"\n🚀 最佳發力點 (負配速跑者):")
            print("-" * 50)
            print(f"  最佳配速轉換點: {results.optimal_kickpoint_km:.1f} 公里")
