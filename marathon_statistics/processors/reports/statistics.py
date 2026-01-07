"""
統計報告處理器
"""

from ...core.base_processor import BaseProcessor
from ...core.context import AnalysisContext


class StatisticsReportProcessor(BaseProcessor):
    """統計報告處理器"""

    name = "StatisticsReport"
    description = "生成綜合統計報告"

    def process(self, context: AnalysisContext) -> AnalysisContext:
        use_chinese = context.use_chinese
        config = context.race_config

        report_lines = []
        report_lines.append("=" * 80)

        if use_chinese:
            report_lines.append(f"台北馬拉松 2025 成績統計報告（{config.name}）")
        else:
            report_lines.append(f"Taipei Marathon 2025 Statistics Report ({config.name_en})")

        report_lines.append("=" * 80)

        # 全體統計
        overall = context.get_statistic('overall')
        if overall:
            report_lines.append("")
            report_lines.append("【全體跑者統計】" if use_chinese else "[Overall Statistics]")
            report_lines.extend(self._format_stats(overall))

        # 性別統計
        gender = context.get_statistic('gender')
        if gender:
            report_lines.append("")
            report_lines.append("【性別分組統計】" if use_chinese else "[Gender Statistics]")
            for gender_name, stats in gender.items():
                report_lines.append(f"\n  {gender_name}:")
                report_lines.extend(self._format_stats(stats, "    "))

        # 男性年齡組統計
        male_age = context.get_statistic('age_groups_男')
        if male_age:
            report_lines.append("")
            report_lines.append("【男性年齡分組統計】" if use_chinese else "[Male Age Group Statistics]")
            for group, stats in male_age.items():
                report_lines.append(f"\n  {group}:")
                report_lines.extend(self._format_stats(stats, "    "))

        # 女性年齡組統計
        female_age = context.get_statistic('age_groups_女')
        if female_age:
            report_lines.append("")
            report_lines.append("【女性年齡分組統計】" if use_chinese else "[Female Age Group Statistics]")
            for group, stats in female_age.items():
                report_lines.append(f"\n  {group}:")
                report_lines.extend(self._format_stats(stats, "    "))

        report_lines.append("")
        report_lines.append("=" * 80)
        report_lines.append("")
        report_lines.append("說明:")
        report_lines.append("  Q1 (前25%門檻): 完賽時間快於此值的跑者佔前 25%")
        report_lines.append("  Q3 (後25%門檻): 完賽時間慢於此值的跑者佔後 25%")
        report_lines.append("  標準差: 衡量完賽時間的離散程度")
        report_lines.append("  變異係數 (CV): 標準差/平均值 × 100%，衡量相對離散程度")

        # 輸出報告
        report = "\n".join(report_lines)
        print("\n" + report)
        context.reports.append(report)

        # 輸出圖表清單
        print(f"\n圖表已儲存至 {context.chart_dir}/:")
        for i, chart_path in enumerate(context.charts, 1):
            print(f"  {i:2d}. {chart_path.name}")

        print(f"\n報告資料夾: {context.report_dir}/")

        return context

    def _format_stats(self, stats: dict, indent: str = "  ") -> list[str]:
        """格式化統計資料"""
        lines = [
            f"{indent}人數: {stats['count']:,}",
            f"{indent}平均完賽時間: {stats['mean_time_str']} (配速: {stats['mean_pace']} min/km)",
            f"{indent}中位數完賽時間: {stats['median_time_str']} (配速: {stats['median_pace']} min/km)",
            f"{indent}Q1 (前25%門檻): {stats['q1_time_str']} (配速: {stats['q1_pace']} min/km)",
            f"{indent}Q3 (後25%門檻): {stats['q3_time_str']} (配速: {stats['q3_pace']} min/km)",
            f"{indent}標準差: {stats['std_time_str']}",
            f"{indent}變異係數 (CV): {stats['cv']:.2f}%",
        ]
        return lines
