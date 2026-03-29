#!/bin/bash
#
# HIS Interface Error Triage - Batch Processing Script (Linux/Mac)
#
# 对目录下所有日志文件批量归因分析
#

# 默认参数
WORKERS=1
INPUT_DIR=""
OUTPUT_DIR=""
FORMAT="plain"
MOCK_MODE=""
VERBOSE=""
RECURSIVE=false

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 帮助信息
show_help() {
    cat << EOF
用法: $(basename "$0") [选项]

选项:
    -i, --input <目录>      输入目录（必需）
    -o, --output <目录>     输出目录（默认为输入目录/batch_results）
    -w, --workers <数量>    并行工作进程数（默认: 1）
    -f, --format <格式>      输出格式: plain/markdown/json（默认: plain）
    -m, --mock              使用mock模式（不调用真实LLM API）
    -v, --verbose           显示详细输出
    -r, --recursive         递归处理子目录
    -h, --help              显示帮助信息

示例:
    $(basename "$0") -i ./data -w 4 -m -v
    $(basename "$0") --input /var/logs/his --format markdown --output /tmp/results

EOF
}

# 解析参数
while [[ $# -gt 0 ]]; do
    case $1 in
        -i|--input)
            INPUT_DIR="$2"
            shift 2
            ;;
        -o|--output)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        -w|--workers)
            WORKERS="$2"
            shift 2
            ;;
        -f|--format)
            FORMAT="$2"
            shift 2
            ;;
        -m|--mock)
            MOCK_MODE="--mock"
            shift
            ;;
        -v|--verbose)
            VERBOSE="--verbose"
            shift
            ;;
        -r|--recursive)
            RECURSIVE=true
            shift
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            echo -e "${RED}错误: 未知参数 $1${NC}"
            show_help
            exit 1
            ;;
    esac
done

# 检查必需参数
if [[ -z "$INPUT_DIR" ]]; then
    echo -e "${RED}错误: 必须指定输入目录 (-i/--input)${NC}"
    show_help
    exit 1
fi

if [[ ! -d "$INPUT_DIR" ]]; then
    echo -e "${RED}错误: 输入目录不存在: $INPUT_DIR${NC}"
    exit 1
fi

# 设置默认输出目录
if [[ -z "$OUTPUT_DIR" ]]; then
    OUTPUT_DIR="${INPUT_DIR}/batch_results"
fi

# 创建输出目录
mkdir -p "$OUTPUT_DIR"

# 统计信息
TOTAL_FILES=0
SUCCESS_FILES=0
FAIL_FILES=0
SKIP_FILES=0
PROCESSED=0

# 获取文件列表
if [[ "$RECURSIVE" == true ]]; then
    mapfile -t FILES < <(find "$INPUT_DIR" -type f \( -name "*.log" -o -name "*.txt" -o -name "*.json" -o -name "*.xml" -o -name "*.hl7" \) 2>/dev/null | sort)
else
    mapfile -t FILES < <(find "$INPUT_DIR" -maxdepth 1 -type f \( -name "*.log" -o -name "*.txt" -o -name "*.json" -o -name "*.xml" -o -name "*.hl7" \) 2>/dev/null | sort)
fi

TOTAL_FILES=${#FILES[@]}

if [[ $TOTAL_FILES -eq 0 ]]; then
    echo -e "${YELLOW}警告: 在 $INPUT_DIR 中未找到日志文件${NC}"
    exit 0
fi

echo -e "${CYAN}========================================${NC}"
echo -e "${CYAN}  HIS接口错误批量归因分析${NC}"
echo -e "${CYAN}========================================${NC}"
echo -e "${BLUE}输入目录:${NC} $INPUT_DIR"
echo -e "${BLUE}输出目录:${NC} $OUTPUT_DIR"
echo -e "${BLUE}并行数:${NC} $WORKERS"
echo -e "${BLUE}格式:${NC} $FORMAT"
echo -e "${BLUE}Mock模式:${NC} $(if [[ -n "$MOCK_MODE" ]]; then echo "是"; else echo "否"; fi)"
echo -e "${BLUE}总文件数:${NC} $TOTAL_FILES"
echo -e "${CYAN}========================================${NC}"
echo ""

# 处理单个文件
process_single_file() {
    local input_file="$1"
    local filename=$(basename "$input_file")
    local basename="${filename%.*}"
    local output_file="${OUTPUT_DIR}/${basename}_result.txt"

    # 构建命令
    local cmd="his-triage analyze \"$input_file\" --format \"$FORMAT\""
    if [[ -n "$MOCK_MODE" ]]; then
        cmd="$cmd --mock"
    fi
    if [[ -n "$VERBOSE" ]]; then
        cmd="$cmd --verbose"
    fi
    cmd="$cmd -o \"$output_file\""

    # 执行命令
    if eval "$cmd" > /dev/null 2>&1; then
        echo -e "${GREEN}[+]$NC $filename"
        return 0
    else
        echo -e "${RED}[-]$NC $filename"
        return 1
    fi
}

# 串行处理（默认）
if [[ $WORKERS -eq 1 ]]; then
    echo -e "${BLUE}开始串行处理...${NC}"

    for input_file in "${FILES[@]}"; do
        PROCESSED=$((PROCESSED + 1))
        echo -ne "\r${CYAN}[${PROCESSED}/${TOTAL_FILES}]${NC} 处理中: $(basename "$input_file") "

        if process_single_file "$input_file"; then
            SUCCESS_FILES=$((SUCCESS_FILES + 1))
        else
            FAIL_FILES=$((FAIL_FILES + 1))
        fi
    done
    echo ""
else
    # 并行处理
    echo -e "${BLUE}开始并行处理 (workers=$WORKERS)...${NC}"

    # 使用 xargs 并行处理
    export OUTPUT_DIR FORMAT MOCK_MODE VERBOSE
    printf "%s\n" "${FILES[@]}" | xargs -P "$WORKERS" -I {} bash -c '
        input_file="{}"
        filename=$(basename "$input_file")
        basename="${filename%.*}"
        output_file="${OUTPUT_DIR}/${basename}_result.txt"

        cmd="his-triage analyze \"$input_file\" --format \"$FORMAT\""
        if [[ -n "$MOCK_MODE" ]]; then
            cmd="$cmd --mock"
        fi
        if [[ -n "$VERBOSE" ]]; then
            cmd="$cmd --verbose"
        fi
        cmd="$cmd -o \"$output_file\""

        if eval "$cmd" > /dev/null 2>&1; then
            echo "[+] $filename"
            exit 0
        else
            echo "[-] $filename"
            exit 1
        fi
    '

    # 统计结果
    for input_file in "${FILES[@]}"; do
        filename=$(basename "$input_file")
        basename="${filename%.*}"
        output_file="${OUTPUT_DIR}/${basename}_result.txt"

        if [[ -f "$output_file" ]]; then
            SUCCESS_FILES=$((SUCCESS_FILES + 1))
        else
            FAIL_FILES=$((FAIL_FILES + 1))
        fi
    done
fi

echo ""
echo -e "${CYAN}========================================${NC}"
echo -e "${CYAN}  批量处理完成${NC}"
echo -e "${CYAN}========================================${NC}"
echo -e "${GREEN}成功:${NC} $SUCCESS_FILES"
echo -e "${RED}失败:${NC} $FAIL_FILES"
echo -e "${BLUE}总耗时:${NC} ${SECONDS}s"
echo -e "${CYAN}========================================${NC}"

# 生成汇总报告
generate_summary_report() {
    local summary_file="${OUTPUT_DIR}/batch_summary_$(date +%Y%m%d_%H%M%S).txt"

    cat > "$summary_file" << EOF
HIS接口错误批量归因分析 - 汇总报告
生成时间: $(date '+%Y-%m-%d %H:%M:%S')
========================================

统计信息:
  总文件数: $TOTAL_FILES
  成功: $SUCCESS_FILES
  失败: $FAIL_FILES

输入目录: $INPUT_DIR
输出目录: $OUTPUT_DIR
并行数: $WORKERS
输出格式: $FORMAT
Mock模式: $(if [[ -n "$MOCK_MODE" ]]; then echo "是"; else echo "否"; fi)

处理的文件:
EOF

    for file in "${FILES[@]}"; do
        echo "  - $(basename "$file")" >> "$summary_file"
    done

    echo ""
    echo -e "${GREEN}汇总报告已保存: $summary_file${NC}"
}

generate_summary_report

exit 0