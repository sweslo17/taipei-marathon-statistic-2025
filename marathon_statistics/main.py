"""
台北馬拉松成績統計分析 - CLI 入口點
"""

import argparse
import sys
from pathlib import Path

from loguru import logger

from .orchestrator import AnalysisGroupRunner


def main():
    """主程式入口"""
    parser = argparse.ArgumentParser(
        description="馬拉松成績統計分析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  # 執行整個分析組
  python -m marathon_statistics run-group configs/analysis_groups/example.yaml

  # 執行分析組中的特定分析
  python -m marathon_statistics run-group configs/example.yaml --analyses basic cross_compare

  # 執行單一分析
  python -m marathon_statistics run-analysis configs/example.yaml -a basic_statistics

  # 列出分析組中的所有分析
  python -m marathon_statistics list-analyses configs/example.yaml

  # 列出所有可用的分析組
  python -m marathon_statistics list-groups
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # ===== run-group 命令 =====
    group_parser = subparsers.add_parser(
        "run-group",
        help="執行分析組",
    )
    group_parser.add_argument(
        "config",
        type=str,
        help="分析組配置檔路徑",
    )
    group_parser.add_argument(
        "--analyses",
        type=str,
        nargs="*",
        help="指定要執行的分析 ID（預設執行全部）",
    )
    group_parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="輸出目錄",
    )
    group_parser.add_argument(
        "--no-timestamp",
        action="store_true",
        help="不在輸出目錄加入時間戳記",
    )

    # ===== run-analysis 命令 =====
    analysis_parser = subparsers.add_parser(
        "run-analysis",
        help="執行單一分析",
    )
    analysis_parser.add_argument(
        "config",
        type=str,
        help="分析組配置檔路徑",
    )
    analysis_parser.add_argument(
        "--analysis",
        "-a",
        type=str,
        required=True,
        help="要執行的分析 ID",
    )
    analysis_parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="輸出目錄",
    )

    # ===== list-analyses 命令 =====
    list_parser = subparsers.add_parser(
        "list-analyses",
        help="列出配置檔中的所有分析",
    )
    list_parser.add_argument(
        "config",
        type=str,
        help="分析組配置檔路徑",
    )

    # ===== list-groups 命令 =====
    subparsers.add_parser(
        "list-groups",
        help="列出所有可用的分析組",
    )

    # ===== list-processors 命令 =====
    subparsers.add_parser(
        "list-processors",
        help="列出所有可用的 Processors",
    )

    args = parser.parse_args()

    # 執行命令
    if args.command == "run-group":
        _run_group_command(args)
    elif args.command == "run-analysis":
        _run_analysis_command(args)
    elif args.command == "list-analyses":
        _list_analyses_command(args)
    elif args.command == "list-groups":
        _list_groups_command(args)
    elif args.command == "list-processors":
        _list_processors_command(args)
    else:
        parser.print_help()
        sys.exit(1)


def _run_group_command(args):
    """執行 run-group 命令"""
    runner = AnalysisGroupRunner(
        output_dir=Path(args.output) if args.output else None,
    )

    results = runner.run_group(
        config_path=args.config,
        analysis_ids=args.analyses,
        with_timestamp=not args.no_timestamp,
    )

    # 檢查結果
    failed = sum(1 for r in results.values() if r.get("status") == "failed")
    if failed > 0:
        sys.exit(1)


def _run_analysis_command(args):
    """執行 run-analysis 命令"""
    runner = AnalysisGroupRunner(
        output_dir=Path(args.output) if args.output else None,
    )

    try:
        context = runner.run_single_analysis(
            config_path=args.config,
            analysis_id=args.analysis,
        )
        logger.info(f"分析完成: {args.analysis}")
        logger.info(f"生成 {len(context.charts)} 張圖表")
    except ValueError as e:
        logger.error(str(e))
        sys.exit(1)


def _list_analyses_command(args):
    """執行 list-analyses 命令"""
    runner = AnalysisGroupRunner()

    try:
        analyses = runner.list_analyses(args.config)
    except FileNotFoundError as e:
        logger.error(f"找不到配置檔: {e}")
        sys.exit(1)

    print(f"\n配置檔: {args.config}")
    print("-" * 60)

    for a in analyses:
        status = "✓" if a["enabled"] else "✗"
        print(f"  [{status}] {a['id']:<30} ({a['type']})")
        print(f"       {a['name']}")
        print(f"       資料來源: {', '.join(a['data_sources'])}")
        print()


def _list_groups_command(args):
    """執行 list-groups 命令"""
    runner = AnalysisGroupRunner()
    groups = runner.list_groups()

    print("\n可用的分析組:")
    print("-" * 60)

    if not groups:
        print("  （沒有找到分析組配置檔）")
        print("  請在 configs/analysis_groups/ 目錄下建立 YAML 配置檔")
    else:
        for g in groups:
            print(f"  {g['id']}")
            print(f"       {g['name']}")
            print(f"       {g['description']}")
            print(f"       包含 {g['analyses_count']} 個分析")
            print()


def _list_processors_command(args):
    """執行 list-processors 命令"""
    from .config.registry import ProcessorRegistry

    processors = ProcessorRegistry.list_all()

    print("\n可用的 Processors:")
    print("-" * 60)

    for name in processors:
        print(f"  - {name}")


if __name__ == "__main__":
    main()
