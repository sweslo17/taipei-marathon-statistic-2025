"""
賽道痛苦指數分析處理器 (Course Pain Map)
"""

from pathlib import Path
from typing import Optional
import math

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import gpxpy
import folium
from folium import plugins

from ...core.context import AnalysisContext
from ...utils.chart_utils import FontSizes
from .base_chart import BaseChartProcessor


class CoursePainProcessor(BaseChartProcessor):
    """
    賽道痛苦指數分析處理器

    演算法邏輯：
    1. 計算每位跑者的「全程平均配速」MeanPace
    2. 計算每位跑者在分段 j 的「配速變異率」R = SegmentPace / MeanPace
       - R > 1: 該段比平均慢（痛苦）
       - R < 1: 該段比平均快
    3. 計算每個分段的所有跑者平均變異率
    """

    name = "CoursePain"
    description = "分析賽道各分段的痛苦指數"
    filename = "course_pain_index.png"

    # 圖表檔名
    overall_filename = "course_pain_overall.png"
    by_group_filename = "course_pain_by_group.png"
    ranking_filename = "course_pain_ranking.png"
    map_filename = "course_pain_map.html"  # 互動式地圖

    # GPX 檔案名稱
    gpx_filename = "2025_GPX.gpx"

    # 分段定義（依據 checkpoint 資料）
    SEGMENTS = [
        {'id': '1', 'name': '0-5K', 'start_km': 0, 'end_km': 5, 'distance': 5000},
        {'id': '2', 'name': '5-10K', 'start_km': 5, 'end_km': 10, 'distance': 5000},
        {'id': '3', 'name': '10-15K', 'start_km': 10, 'end_km': 15, 'distance': 5000},
        {'id': '4', 'name': '15-20K', 'start_km': 15, 'end_km': 20, 'distance': 5000},
        {'id': '5', 'name': '20-21K', 'start_km': 20, 'end_km': 21.097, 'distance': 1097},
        {'id': '6', 'name': '21-25K', 'start_km': 21.097, 'end_km': 25, 'distance': 3903},
        {'id': '7', 'name': '25-26.8K', 'start_km': 25, 'end_km': 26.8, 'distance': 1800},
        {'id': '8', 'name': '26.8-30K', 'start_km': 26.8, 'end_km': 30, 'distance': 3200},
        {'id': '9', 'name': '30-35K', 'start_km': 30, 'end_km': 35, 'distance': 5000},
        {'id': '10', 'name': '35-40K', 'start_km': 35, 'end_km': 40, 'distance': 5000},
        {'id': '11', 'name': '40-終點', 'start_km': 40, 'end_km': 42.195, 'distance': 2195},
    ]

    # 各分段對應的地標（依據 route.png）
    SEGMENT_LANDMARKS = {
        '0-5K': '市府→仁愛路→中山南路',
        '5-10K': '中山南路→杭州南路→愛國西路',
        '10-15K': '重慶南路→臺大醫院→中山北路一段',
        '15-20K': '中山北路二至四段→中山橋',
        '20-21K': '環東大道（上高架）',
        '21-25K': '環東大道：堤頂大道段',
        '25-26.8K': '環東大道（下高架）→南港展覽館',
        '26.8-30K': '南港→經貿一路→南湖河濱',
        '30-35K': '南湖河濱→成美河濱→觀山河濱',
        '35-40K': '觀山河濱→迎風河濱→塔悠路',
        '40-終點': '塔悠路→南京東路→台北田徑場',
    }

    # 跑者分群定義（依完賽時間，根據台北馬實際分布調整）
    RUNNER_GROUPS = {
        'elite': {'name': '精英選手', 'min': 0, 'max': 180, 'color': '#E91E63'},       # < 3:00
        'advanced': {'name': '進階跑者', 'min': 180, 'max': 210, 'color': '#9C27B0'},  # 3:00-3:30
        'middle': {'name': '中堅跑者', 'min': 210, 'max': 240, 'color': '#2196F3'},    # 3:30-4:00
        'casual': {'name': '一般跑者', 'min': 240, 'max': 270, 'color': '#4CAF50'},    # 4:00-4:30
        'finisher': {'name': '完賽跑者', 'min': 270, 'max': 999, 'color': '#FF9800'},  # > 4:30
    }

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        df = context.df
        use_chinese = context.use_chinese

        # 計算痛苦指數
        pain_data = self._calculate_pain_index(df)

        if pain_data is None or pain_data.empty:
            print("  無法計算痛苦指數（分段資料不足）")
            return None

        # 儲存統計資料
        context.set_statistic('course_pain', pain_data.to_dict('records'))

        # 圖表 1：整體痛苦指數
        overall_path = self._generate_overall_chart(pain_data, context)

        # 圖表 2：分群痛苦指數
        group_path = self._generate_group_chart(df, context)

        # 圖表 3：殺手路段排行
        ranking_path = self._generate_ranking_chart(pain_data, context)

        # 圖表 4：台北市地圖熱力圖
        map_path = self._generate_map_chart(pain_data, context)

        # 輸出報告
        self._print_report(pain_data, context)

        return overall_path

    def _calculate_pain_index(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """計算各分段的痛苦指數"""
        all_runner_segments = []

        for _, row in df.iterrows():
            # 取得完賽時間（秒）
            finish_time = row.get('chip_time_seconds')
            if pd.isna(finish_time) or finish_time <= 0:
                continue

            # 全程平均配速 (秒/公里)
            total_distance = 42195  # 公尺
            mean_pace = finish_time / (total_distance / 1000)

            # 取得分段資料
            raw_record = row.get('raw_record', {})
            if not isinstance(raw_record, dict):
                continue

            checkpoints = raw_record.get('cp', {})
            if not checkpoints:
                continue

            # 計算各分段配速變異率
            prev_chip_time = 0
            for seg in self.SEGMENTS:
                cp_id = seg['id']
                cp_data = checkpoints.get(cp_id, {})

                if not cp_data:
                    continue

                chip_time = cp_data.get('chip_time', 0)
                if chip_time <= prev_chip_time:
                    continue

                # 分段時間
                segment_time = chip_time - prev_chip_time
                # 分段距離（公尺）
                segment_distance = seg['distance']
                # 分段配速 (秒/公里)
                segment_pace = segment_time / (segment_distance / 1000)

                # 配速變異率
                if mean_pace > 0:
                    pain_ratio = segment_pace / mean_pace
                else:
                    pain_ratio = 1.0

                all_runner_segments.append({
                    'segment': seg['name'],
                    'segment_id': cp_id,
                    'pain_ratio': pain_ratio,
                    'finish_time_min': finish_time / 60,
                })

                prev_chip_time = chip_time

        if not all_runner_segments:
            return None

        # 建立 DataFrame
        segments_df = pd.DataFrame(all_runner_segments)

        # 計算每個分段的平均痛苦指數
        pain_summary = segments_df.groupby('segment').agg({
            'pain_ratio': ['mean', 'std', 'median', 'count'],
        }).reset_index()

        pain_summary.columns = ['segment', 'mean_pain', 'std_pain', 'median_pain', 'count']

        # 依分段順序排序
        segment_order = [seg['name'] for seg in self.SEGMENTS]
        pain_summary['sort_order'] = pain_summary['segment'].apply(
            lambda x: segment_order.index(x) if x in segment_order else 999
        )
        pain_summary = pain_summary.sort_values('sort_order').reset_index(drop=True)

        # 加入地標資訊
        pain_summary['landmark'] = pain_summary['segment'].map(self.SEGMENT_LANDMARKS)

        return pain_summary

    def _calculate_pain_by_group(self, df: pd.DataFrame) -> dict:
        """計算各群體的分段痛苦指數"""
        group_results = {}

        for group_key, group_info in self.RUNNER_GROUPS.items():
            min_time = group_info['min'] * 60  # 轉換為秒
            max_time = group_info['max'] * 60

            # 篩選該群體的跑者
            group_df = df[
                (df['chip_time_seconds'] >= min_time) &
                (df['chip_time_seconds'] < max_time)
            ]

            if len(group_df) < 10:  # 至少要有 10 人
                continue

            # 計算該群體的痛苦指數
            pain_data = self._calculate_pain_index(group_df)
            if pain_data is not None:
                group_results[group_key] = {
                    'name': group_info['name'],
                    'color': group_info['color'],
                    'count': len(group_df),
                    'pain_data': pain_data,
                }

        return group_results

    def _generate_overall_chart(
        self, pain_data: pd.DataFrame, context: AnalysisContext
    ) -> Path:
        """圖表 1：整體痛苦指數長條圖"""
        use_chinese = context.use_chinese

        fig, ax = plt.subplots(figsize=(14, 8))

        segments = pain_data['segment'].tolist()
        pain_values = pain_data['mean_pain'].tolist()
        landmarks = pain_data['landmark'].tolist()

        x_pos = np.arange(len(segments))

        # 根據痛苦程度設定顏色
        colors = []
        for val in pain_values:
            if val >= 1.10:
                colors.append('#D32F2F')  # 紅色 - 非常痛苦
            elif val >= 1.05:
                colors.append('#FF5722')  # 橘紅 - 痛苦
            elif val >= 1.02:
                colors.append('#FF9800')  # 橘色 - 稍痛苦
            elif val <= 0.95:
                colors.append('#4CAF50')  # 綠色 - 輕鬆
            elif val <= 0.98:
                colors.append('#8BC34A')  # 淺綠 - 稍輕鬆
            else:
                colors.append('#FFC107')  # 黃色 - 正常

        bars = ax.bar(x_pos, pain_values, color=colors, alpha=0.8, edgecolor='black', linewidth=0.5)

        # 標記數值
        for i, (val, bar) in enumerate(zip(pain_values, bars)):
            offset = 0.01 if val >= 1 else -0.02
            va = 'bottom' if val >= 1 else 'top'
            pct = (val - 1) * 100
            sign = '+' if pct >= 0 else ''
            ax.annotate(f'{sign}{pct:.1f}%',
                       xy=(i, val + offset),
                       ha='center', va=va,
                       fontsize=FontSizes.ANNOTATION - 1,
                       fontweight='bold')

        # 基準線
        ax.axhline(1.0, color='red', linestyle='--', linewidth=2, label='基準配速 (1.0)')

        # X 軸標籤（只顯示分段名稱，旋轉避免重疊）
        ax.set_xticks(x_pos)
        ax.set_xticklabels(segments, fontsize=FontSizes.TICK_LABEL, rotation=45, ha='right')

        # 設定 Y 軸範圍
        y_min = min(min(pain_values) - 0.05, 0.90)
        y_max = max(max(pain_values) + 0.05, 1.15)
        ax.set_ylim(y_min, y_max)

        if use_chinese:
            ax.set_xlabel('賽道分段', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('痛苦指數 (Pain Index)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title('台北馬拉松賽道痛苦指數地圖\n'
                        '(>1.0 表示該段比平均配速慢，數值越高越痛苦)',
                        fontsize=FontSizes.TITLE, fontweight='bold')
        else:
            ax.set_xlabel('Course Segment', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('Pain Index', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title('Taipei Marathon Course Pain Map',
                        fontsize=FontSizes.TITLE, fontweight='bold')

        ax.legend(fontsize=FontSizes.LEGEND)
        ax.grid(axis='y', alpha=0.3)
        ax.tick_params(axis='y', labelsize=FontSizes.TICK_LABEL)

        # 加入顏色圖例
        legend_elements = [
            mpatches.Patch(color='#D32F2F', label='非常痛苦 (≥+10%)'),
            mpatches.Patch(color='#FF5722', label='痛苦 (+5%~+10%)'),
            mpatches.Patch(color='#FF9800', label='稍痛苦 (+2%~+5%)'),
            mpatches.Patch(color='#FFC107', label='正常 (±2%)'),
            mpatches.Patch(color='#8BC34A', label='稍輕鬆 (-2%~-5%)'),
            mpatches.Patch(color='#4CAF50', label='輕鬆 (≤-5%)'),
        ]
        ax.legend(handles=legend_elements, loc='upper left', fontsize=FontSizes.LEGEND - 1)

        plt.tight_layout()

        output_path = context.chart_dir / self.overall_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)
        print(f"  圖表已儲存: {output_path}")
        return output_path

    def _generate_group_chart(
        self, df: pd.DataFrame, context: AnalysisContext
    ) -> Path:
        """圖表 2：分群痛苦指數比較圖"""
        use_chinese = context.use_chinese

        group_results = self._calculate_pain_by_group(df)

        if not group_results:
            return None

        fig, ax = plt.subplots(figsize=(16, 8))

        segments = [seg['name'] for seg in self.SEGMENTS]
        x_pos = np.arange(len(segments))
        width = 0.15
        n_groups = len(group_results)

        for i, (group_key, group_data) in enumerate(group_results.items()):
            pain_data = group_data['pain_data']
            # 確保順序一致
            pain_values = []
            for seg in segments:
                row = pain_data[pain_data['segment'] == seg]
                if not row.empty:
                    pain_values.append(row['mean_pain'].values[0])
                else:
                    pain_values.append(1.0)

            offset = (i - n_groups / 2 + 0.5) * width
            bars = ax.bar(x_pos + offset, pain_values, width,
                         label=f"{group_data['name']} (n={group_data['count']:,})",
                         color=group_data['color'], alpha=0.8)

        # 基準線
        ax.axhline(1.0, color='red', linestyle='--', linewidth=2)

        ax.set_xticks(x_pos)
        ax.set_xticklabels(segments, fontsize=FontSizes.TICK_LABEL, rotation=45, ha='right')

        y_min = 0.85
        y_max = 1.25
        ax.set_ylim(y_min, y_max)

        if use_chinese:
            ax.set_xlabel('賽道分段', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('痛苦指數 (Pain Index)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title('台北馬拉松各群體賽道痛苦指數比較',
                        fontsize=FontSizes.TITLE, fontweight='bold')
        else:
            ax.set_xlabel('Course Segment', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('Pain Index', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title('Course Pain Index by Runner Group',
                        fontsize=FontSizes.TITLE, fontweight='bold')

        ax.legend(fontsize=FontSizes.LEGEND, loc='upper left')
        ax.grid(axis='y', alpha=0.3)
        ax.tick_params(axis='y', labelsize=FontSizes.TICK_LABEL)

        # 加入分群定義說明
        group_def_text = (
            '分群定義：精英選手 <3:00 | 進階跑者 3:00-3:30 | '
            '中堅跑者 3:30-4:00 | 一般跑者 4:00-4:30 | 完賽跑者 >4:30'
        )
        fig.text(0.5, 0.02, group_def_text, ha='center', fontsize=FontSizes.ANNOTATION,
                style='italic', color='#666666')

        plt.tight_layout(rect=[0, 0.05, 1, 1])

        output_path = context.chart_dir / self.by_group_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)
        print(f"  圖表已儲存: {output_path}")
        return output_path

    def _generate_ranking_chart(
        self, pain_data: pd.DataFrame, context: AnalysisContext
    ) -> Path:
        """圖表 3：殺手路段排行榜"""
        use_chinese = context.use_chinese

        # 依痛苦指數排序
        ranked = pain_data.sort_values('mean_pain', ascending=False).reset_index(drop=True)

        fig, ax = plt.subplots(figsize=(12, 8))

        segments = ranked['segment'].tolist()
        pain_values = ranked['mean_pain'].tolist()
        landmarks = ranked['landmark'].tolist()

        y_pos = np.arange(len(segments))

        # 顏色
        colors = []
        for val in pain_values:
            if val >= 1.10:
                colors.append('#D32F2F')
            elif val >= 1.05:
                colors.append('#FF5722')
            elif val >= 1.02:
                colors.append('#FF9800')
            elif val <= 0.95:
                colors.append('#4CAF50')
            elif val <= 0.98:
                colors.append('#8BC34A')
            else:
                colors.append('#FFC107')

        bars = ax.barh(y_pos, pain_values, color=colors, alpha=0.8, edgecolor='black', linewidth=0.5)

        # 標記數值和地標
        for i, (val, lm) in enumerate(zip(pain_values, landmarks)):
            pct = (val - 1) * 100
            sign = '+' if pct >= 0 else ''
            ax.annotate(f'{sign}{pct:.1f}%',
                       xy=(val + 0.005, i),
                       ha='left', va='center',
                       fontsize=FontSizes.ANNOTATION,
                       fontweight='bold')

        # 基準線
        ax.axvline(1.0, color='red', linestyle='--', linewidth=2)

        # Y 軸標籤
        labels = [f'#{i+1} {seg}\n({lm[:15]}...)' if len(lm) > 15 else f'#{i+1} {seg}\n({lm})'
                  for i, (seg, lm) in enumerate(zip(segments, landmarks))]
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=FontSizes.TICK_LABEL)
        ax.invert_yaxis()

        x_min = min(min(pain_values) - 0.05, 0.90)
        x_max = max(max(pain_values) + 0.10, 1.15)
        ax.set_xlim(x_min, x_max)

        if use_chinese:
            ax.set_xlabel('痛苦指數 (Pain Index)', fontsize=FontSizes.AXIS_LABEL)
            ax.set_ylabel('', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title('台北馬拉松殺手路段排行榜\n'
                        '(依痛苦指數由高至低排序)',
                        fontsize=FontSizes.TITLE, fontweight='bold')
        else:
            ax.set_xlabel('Pain Index', fontsize=FontSizes.AXIS_LABEL)
            ax.set_title('Taipei Marathon - Killer Segments Ranking',
                        fontsize=FontSizes.TITLE, fontweight='bold')

        ax.grid(axis='x', alpha=0.3)

        plt.tight_layout()

        output_path = context.chart_dir / self.ranking_filename
        fig.savefig(output_path, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)
        print(f"  圖表已儲存: {output_path}")
        return output_path

    def _generate_map_chart(
        self, pain_data: pd.DataFrame, context: AnalysisContext
    ) -> Path | None:
        """圖表 4：台北市地圖熱力圖"""
        gpx_path = context.base_dir / self.gpx_filename

        if not gpx_path.exists():
            print(f"  GPX 檔案不存在: {gpx_path}")
            return None

        # 讀取 GPX 檔案
        with open(gpx_path, 'r', encoding='utf-8') as f:
            gpx = gpxpy.parse(f)

        # 取得所有軌跡點
        points = []
        for track in gpx.tracks:
            for segment in track.segments:
                for point in segment.points:
                    points.append({
                        'lat': point.latitude,
                        'lon': point.longitude,
                        'ele': point.elevation,
                    })

        if not points:
            print("  GPX 檔案中無軌跡點")
            return None

        # 計算每個點的累計距離
        total_distance = 0
        for i, point in enumerate(points):
            if i == 0:
                point['distance'] = 0
            else:
                prev = points[i - 1]
                dist = self._haversine(
                    prev['lat'], prev['lon'],
                    point['lat'], point['lon']
                )
                total_distance += dist
                point['distance'] = total_distance

        # 建立痛苦指數對照表（依公里數）
        pain_by_km = {}
        for _, row in pain_data.iterrows():
            seg_name = row['segment']
            pain_val = row['mean_pain']
            # 找到對應的分段
            for seg in self.SEGMENTS:
                if seg['name'] == seg_name:
                    pain_by_km[seg_name] = {
                        'start_km': seg['start_km'],
                        'end_km': seg['end_km'],
                        'pain': pain_val,
                        'landmark': row['landmark'],
                    }
                    break

        # 為每個點標記痛苦指數
        for point in points:
            km = point['distance'] / 1000
            point['pain'] = 1.0
            point['segment'] = ''
            for seg_name, seg_info in pain_by_km.items():
                if seg_info['start_km'] <= km < seg_info['end_km']:
                    point['pain'] = seg_info['pain']
                    point['segment'] = seg_name
                    break

        # 建立 Folium 地圖
        center_lat = sum(p['lat'] for p in points) / len(points)
        center_lon = sum(p['lon'] for p in points) / len(points)

        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=13,
            tiles='CartoDB positron'
        )

        # 依痛苦指數分段繪製路線
        current_segment = None
        segment_points = []

        for point in points:
            if point['segment'] != current_segment:
                # 繪製上一段
                if segment_points and current_segment:
                    self._draw_segment_on_map(
                        m, segment_points, current_segment, pain_by_km
                    )
                current_segment = point['segment']
                segment_points = [(point['lat'], point['lon'])]
            else:
                segment_points.append((point['lat'], point['lon']))

        # 繪製最後一段
        if segment_points and current_segment:
            self._draw_segment_on_map(
                m, segment_points, current_segment, pain_by_km
            )

        # 加入公里標記
        km_markers = [5, 10, 15, 20, 21.0975, 25, 30, 35, 40]
        for km in km_markers:
            target_dist = km * 1000
            closest_point = min(points, key=lambda p: abs(p['distance'] - target_dist))
            km_label = f"{km:.1f}K" if km == 21.0975 else f"{int(km)}K"

            # 使用更明顯的框框樣式
            km_html = f'''
                <div style="
                    font-size: 11px;
                    font-weight: bold;
                    color: #333;
                    background-color: white;
                    padding: 3px 6px;
                    border-radius: 4px;
                    border: 2px solid #333;
                    box-shadow: 1px 1px 3px rgba(0,0,0,0.3);
                    white-space: nowrap;
                ">{km_label}</div>
            '''
            folium.Marker(
                location=[closest_point['lat'], closest_point['lon']],
                icon=folium.DivIcon(
                    html=km_html,
                    icon_size=(40, 20),
                    icon_anchor=(20, 10),
                ),
            ).add_to(m)

        # 加入路段標註（環東大道）
        highway_km = 23.5  # 環東大道中間位置
        highway_point = min(points, key=lambda p: abs(p['distance'] - highway_km * 1000))
        highway_html = '''
            <div style="
                font-size: 13px;
                font-weight: bold;
                color: white;
                background-color: #1565C0;
                padding: 4px 8px;
                border-radius: 4px;
                border: 2px solid #0D47A1;
                box-shadow: 1px 1px 3px rgba(0,0,0,0.4);
                white-space: nowrap;
            ">環東大道 (20K-26.8K)</div>
        '''
        folium.Marker(
            location=[highway_point['lat'], highway_point['lon']],
            icon=folium.DivIcon(
                html=highway_html,
                icon_size=(140, 25),
                icon_anchor=(70, 12),
            ),
        ).add_to(m)

        # 加入起終點標記
        start_point = points[0]
        end_point = points[-1]

        folium.Marker(
            location=[start_point['lat'], start_point['lon']],
            popup='起點：市府廣場 / 終點：台北田徑場',
            icon=folium.Icon(color='green', icon='flag'),
        ).add_to(m)

        # 加入圖例（右下角，大字體，緊湊行距）
        legend_html = '''
        <div style="position: fixed; bottom: 30px; right: 20px; z-index: 1000;
                    background-color: white; padding: 12px 15px; border-radius: 8px;
                    border: 2px solid #333; font-size: 16px; line-height: 1.4;
                    box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
            <b style="font-size: 18px;">台北馬拉松痛苦指數地圖</b><br>
            <i style="background: #D32F2F; width: 28px; height: 14px; display: inline-block; vertical-align: middle; margin-right: 6px;"></i>非常痛苦 (≥+10%)<br>
            <i style="background: #FF5722; width: 28px; height: 14px; display: inline-block; vertical-align: middle; margin-right: 6px;"></i>痛苦 (+5%~+10%)<br>
            <i style="background: #FF9800; width: 28px; height: 14px; display: inline-block; vertical-align: middle; margin-right: 6px;"></i>稍痛苦 (+2%~+5%)<br>
            <i style="background: #FFC107; width: 28px; height: 14px; display: inline-block; vertical-align: middle; margin-right: 6px;"></i>正常 (±2%)<br>
            <i style="background: #8BC34A; width: 28px; height: 14px; display: inline-block; vertical-align: middle; margin-right: 6px;"></i>稍輕鬆 (-2%~-5%)<br>
            <i style="background: #4CAF50; width: 28px; height: 14px; display: inline-block; vertical-align: middle; margin-right: 6px;"></i>輕鬆 (≤-5%)
        </div>
        '''
        m.get_root().html.add_child(folium.Element(legend_html))

        # 儲存地圖
        output_path = context.chart_dir / self.map_filename
        m.save(str(output_path))
        print(f"  地圖已儲存: {output_path}")
        return output_path

    def _draw_segment_on_map(
        self, m: folium.Map, points: list, segment_name: str, pain_by_km: dict
    ) -> None:
        """在地圖上繪製一個分段"""
        if segment_name not in pain_by_km:
            return

        pain_info = pain_by_km[segment_name]
        pain_val = pain_info['pain']
        landmark = pain_info['landmark']

        # 根據痛苦指數設定顏色
        if pain_val >= 1.10:
            color = '#D32F2F'
        elif pain_val >= 1.05:
            color = '#FF5722'
        elif pain_val >= 1.02:
            color = '#FF9800'
        elif pain_val <= 0.95:
            color = '#4CAF50'
        elif pain_val <= 0.98:
            color = '#8BC34A'
        else:
            color = '#FFC107'

        pct = (pain_val - 1) * 100
        sign = '+' if pct >= 0 else ''

        folium.PolyLine(
            points,
            color=color,
            weight=6,
            opacity=0.8,
            popup=f"<b>{segment_name}</b><br>{landmark}<br>痛苦指數: {sign}{pct:.1f}%",
        ).add_to(m)

    def _haversine(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """計算兩點之間的距離（公尺）"""
        R = 6371000  # 地球半徑（公尺）
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = math.sin(delta_phi / 2) ** 2 + \
            math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return R * c

    def _print_report(self, pain_data: pd.DataFrame, context: AnalysisContext) -> None:
        """輸出分析報告"""
        print("\n" + "="*70)
        print("【賽道痛苦指數分析 (Course Pain Map)】")
        print("="*70)

        print("\n📌 演算法說明：")
        print("-" * 50)
        print("痛苦指數 = 分段配速 ÷ 全程平均配速")
        print("  • >1.0：該段比平均慢（痛苦）")
        print("  • <1.0：該段比平均快（輕鬆）")
        print("  • =1.0：與平均一致")

        print("\n📊 各分段痛苦指數：")
        print("-" * 70)
        print(f"{'排名':<4} {'分段':<12} {'痛苦指數':>10} {'變化':>10} {'地標':<25}")
        print("-" * 70)

        ranked = pain_data.sort_values('mean_pain', ascending=False).reset_index(drop=True)
        for i, row in ranked.iterrows():
            pct = (row['mean_pain'] - 1) * 100
            sign = '+' if pct >= 0 else ''
            landmark = row['landmark'][:22] + '...' if len(row['landmark']) > 22 else row['landmark']
            print(f"#{i+1:<3} {row['segment']:<12} {row['mean_pain']:>10.4f} {sign}{pct:>9.2f}% {landmark:<25}")

        # 殺手路段 Top 3
        print("\n🔥 殺手路段 Top 3：")
        print("-" * 50)
        for i, row in ranked.head(3).iterrows():
            pct = (row['mean_pain'] - 1) * 100
            print(f"  #{i+1} {row['segment']}: +{pct:.2f}% ({row['landmark']})")

        # 輕鬆路段 Top 3
        print("\n🌿 輕鬆路段 Top 3：")
        print("-" * 50)
        easy_segments = ranked.tail(3).iloc[::-1]
        for i, (_, row) in enumerate(easy_segments.iterrows(), 1):
            pct = (row['mean_pain'] - 1) * 100
            print(f"  #{i} {row['segment']}: {pct:.2f}% ({row['landmark']})")
