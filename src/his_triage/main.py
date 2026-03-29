"""
HIS Interface Error Triage - CLI Entry Point

HIS接口错误智能归因工单生成器命令行入口。
"""

import argparse
import sys

from his_triage.formatters import format_json, format_markdown, format_plain
from his_triage.triage import TriageEngine

try:
    from termcolor import colored
except ImportError:

    def colored(text, color=None, attrs=None):  # type: ignore[misc]
        return text


def main():
    parser = argparse.ArgumentParser(
        prog="his-triage",
        description="HIS接口错误智能归因工单生成器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  his-triage analyze data/sample_json.log
  his-triage analyze data/sample_hl7.log --format markdown
  his-triage analyze data/sample_xml.log --mock --output result.md
        """
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0"
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    analyze_parser = subparsers.add_parser("analyze", help="分析日志文件")
    analyze_parser.add_argument(
        "input",
        nargs="?",
        type=argparse.FileType("r", encoding="utf-8"),
        default=sys.stdin,
        help="输入日志文件（默认为标准输入）"
    )
    analyze_parser.add_argument(
        "--format",
        choices=["plain", "markdown", "json"],
        default="plain",
        help="输出格式（默认: plain）"
    )
    analyze_parser.add_argument(
        "--mock",
        action="store_true",
        help="使用mock模式（不调用真实LLM API）"
    )
    analyze_parser.add_argument(
        "--output", "-o",
        type=argparse.FileType("w", encoding="utf-8"),
        help="输出文件（默认为标准输出）"
    )
    analyze_parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="显示详细输出"
    )

    args = parser.parse_args()

    if args.command == "analyze":
        try:
            if args.verbose:
                print(colored("[*] 开始分析日志...", "cyan"))

            content = args.input.read()
            engine = TriageEngine(mock_mode=args.mock)

            if args.verbose:
                mode_label = "Mock模式" if args.mock else "LLM模式"
                print(colored(f"[*] 运行模式: {mode_label}", "cyan"))

            results = engine.triage_single(content)

            if args.verbose:
                confidence = getattr(results, 'confidence', None)
                if confidence is not None:
                    conf_color = "green" if confidence >= 0.7 else "yellow" if confidence >= 0.4 else "red"
                    print(colored(f"[*] 匹配置信度: {confidence:.2f}", conf_color))

            if args.format == "plain":
                output = format_plain(results)
            elif args.format == "markdown":
                output = format_markdown(results)
            else:
                output = format_json(results)

            if args.output:
                args.output.write(output)
                if args.verbose:
                    print(colored(f"[+] 结果已写入: {args.output.name}", "green"))
            else:
                print(output)

            return 0

        except Exception as e:
            print(colored(f"[错误] {e}", "red"), file=sys.stderr)
            if args.verbose:
                import traceback
                traceback.print_exc()
            return 1

    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
