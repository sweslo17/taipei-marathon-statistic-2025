"""
台北馬拉松成績統計分析 - 入口點
"""

import argparse
from pathlib import Path

from .analyzer import MarathonAnalyzer
from .risk_analyzer import RiskAnalyzer
from .models.race_config import RaceConfig


def main():
    """主程式入口"""
    parser = argparse.ArgumentParser(
        description='台北馬拉松成績統計分析',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  python -m marathon_statistics                    # 執行全馬基礎分析
  python -m marathon_statistics --half             # 執行半馬分析
  python -m marathon_statistics --risk             # 執行風險分析
  python -m marathon_statistics --data custom.jsonl  # 使用自訂資料檔

分析類型:
  基礎分析 (預設): 完賽時間分布、性別/年齡/國籍統計、配速策略分析
  風險分析 (--risk): DNF 率分析、Monte Carlo 模擬、存活漏斗、僵屍超車
        """
    )

    parser.add_argument(
        '--half',
        action='store_true',
        help='分析半馬資料（預設為全馬）'
    )

    parser.add_argument(
        '--risk',
        action='store_true',
        help='執行風險與波動性分析（DNF 分析、Monte Carlo 模擬等）'
    )

    parser.add_argument(
        '--data',
        type=str,
        default=None,
        help='指定資料檔案路徑'
    )

    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='指定輸出目錄'
    )

    args = parser.parse_args()

    # 建立比賽設定
    if args.half:
        data_file = args.data or 'brave_log_2025_half_data.jsonl'
        config = RaceConfig.half_marathon(data_file)
    else:
        data_file = args.data or 'brave_log_2025_data.jsonl'
        config = RaceConfig.full_marathon(data_file)

    # 設定輸出目錄
    base_dir = Path(args.output) if args.output else Path(__file__).parent.parent

    # 根據分析類型執行
    if args.risk:
        analyzer = RiskAnalyzer(config, base_dir)
    else:
        analyzer = MarathonAnalyzer(config, base_dir)

    analyzer.run()


if __name__ == '__main__':
    main()
