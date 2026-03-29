# HIS接口错误智能归因工单生成器

分析HIS集成平台接口报错日志，用LLM按「业务语义+可能责任方+建议排查顺序」自动分类，生成可直接粘贴进ITSM的工单说明，减少信息科人工沟通成本，加快接口故障定位。

## 项目简介

本工具用于帮助医院信息科快速处理HIS（医院信息系统）集成平台的接口报错日志。通过智能分析，自动归类错误类型，识别可能的责任方，并生成标准化工单说明。

### 核心功能

- **多格式日志解析**：支持HL7、XML、JSON三种常见HIS接口日志格式
- **智能错误归因**：基于规则的快速匹配 + LLM深度分析
- **工单自动生成**：输出可直接粘贴到ITSM系统的标准化工单说明
- **批量处理**：支持对目录下所有日志文件批量分析

## 技术架构

```
┌─────────────────────────────────────────────────────────┐
│                      CLI 入口                            │
│         (Python CLI + TypeScript CLI Wrapper)           │
└───────────────────────┬─────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────┐
│                   归因引擎 TriageEngine                   │
│  ┌─────────────┐  ┌─────────────┐  ┌────────────────┐  │
│  │ 日志解析器   │→ │ 规则引擎    │→ │  LLM 归因模块  │  │
│  │Parsers     │  │Rules Engine │  │ (可选)         │  │
│  └─────────────┘  └─────────────┘  └────────────────┘  │
└───────────────────────┬─────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────┐
│                 工单格式化器 TicketFormatter             │
│      (纯文本 / Markdown / JSON 三种输出格式)            │
└─────────────────────────────────────────────────────────┘
```

### 目录结构

```
his-interface-error-triage/
├── bin/               # TypeScript CLI 入口
├── lib/               # Python 核心库
│   ├── parsers/       # 日志解析器（HL7/XML/JSON）
│   ├── engine/        # 规则引擎
│   ├── llm/           # LLM 调用封装
│   ├── triage/        # 归因逻辑
│   └── formatters/    # 工单格式化
├── src/               # Python CLI 入口
├── data/              # 示例日志数据
└── tests/             # 单元测试
```

## 安装

### 环境要求

- **Python**: 3.8 或更高版本
- **Node.js**: 14.0.0 或更高版本
- **npm**: 6.0.0 或更高版本（随 Node.js 一起安装）

### 安装步骤

#### 1. 克隆项目

```bash
git clone <repository-url>
cd his-interface-error-triage
```

#### 2. 安装 Python 依赖

```bash
# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装项目
pip install -e .
```

#### 3. 安装 Node.js 依赖

```bash
npm install
```

#### 4. 验证安装

```bash
# 验证 Python CLI
his-triage --help

# 验证 TypeScript CLI
npx his-triage --help
```

### 可选：配置 API Key

如需使用 LLM 深度分析功能，需配置 Anthropic API Key：

```bash
# Linux/Mac
export ANTHROPIC_API_KEY=sk-ant-xxxxx

# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="sk-ant-xxxxx"
```

或直接使用 `--mock` 参数进行测试，无需配置 API Key。

## 使用方法

### 基本用法

#### 分析单个日志文件

```bash
# Python CLI - 自动检测格式
python -m his_triage data/sample_json.log

# TypeScript CLI
npx his-triage analyze data/sample_json.log
```

工具会自动检测日志格式（HL7/XML/JSON）并进行分析。

#### 使用 Mock 模式（无需 API Key）

Mock 模式使用预设规则返回归因结果，适合测试或无网络环境：

```bash
# Python CLI
python -m his_triage data/sample_json.log --mock

# TypeScript CLI
npx his-triage analyze data/sample_json.log --mock
```

#### 指定输出格式

支持三种输出格式：`plain`（纯文本）、`markdown`（Markdown）、`json`（JSON）：

```bash
# Python CLI
python -m his_triage data/sample_json.log --format markdown --output result.md
python -m his_triage data/sample_json.log --format json --output result.json

# TypeScript CLI
npx his-triage analyze data/sample_json.log --format markdown --output result.md
npx his-triage analyze data/sample_json.log --format json --output result.json
```

#### 批量处理

对目录下所有日志文件进行批量分析：

```bash
# Python CLI - 使用通配符
python -m his_triage data/*.log

# Python CLI - 使用 --batch 参数
python -m his_triage data/ --batch

# TypeScript CLI - 串行处理
npx his-triage analyze data/ --batch

# TypeScript CLI - 并行处理（4 个 workers）
npx his-triage analyze data/ --batch --workers 4
```

#### 详细输出模式

使用 `--verbose` 查看详细的分析过程：

```bash
# Python CLI
python -m his_triage data/sample_json.log --mock --verbose

# TypeScript CLI
npx his-triage analyze data/sample_json.log --mock --verbose
```

#### 从标准输入读取

支持通过管道输入日志内容：

```bash
cat data/sample_json.log | python -m his_triage --mock
```

### 输出格式说明

#### Plain（纯文本）格式

适合直接复制到 IT服务管理系统（ITSM）或通过邮件发送：

```
==========================================
HIS接口错误归因分析报告
==========================================

【错误摘要】
...

【可能责任方】
...

【错误类别】
...

【建议排查顺序】
...

【建议工单内容】
...
```

#### Markdown 格式

适合生成报告文档或在内部 Wiki 使用：

```markdown
## 错误摘要

| 字段 | 值 |
|------|-----|
| 源系统 | ... |
| 目标系统 | ... |
...

## 建议排查顺序

1. 步骤一
2. 步骤二
...
```

#### JSON 格式

适合程序对接或进一步处理：

```json
{
  "error_summary": {
    "source_system": "...",
    "target_system": "...",
    ...
  },
  "responsibility_party": "...",
  ...
}
```

### 使用场景示例

#### 场景一：处理 LIS 系统接口报错

```bash
# 分析 LIS 检验系统日志
npx his-triage analyze data/lis_interface_error.log --format markdown --output lis_ticket.md

# 查看结果
cat lis_ticket.md
```

#### 场景二：批量巡检多个接口日志

```bash
# 对 data/interfaces/ 目录下所有日志进行分析
npx his-triage analyze data/interfaces/ --batch --workers 4 --format json --output batch_report.json
```

#### 场景三：集成到现有运维流程

```bash
# 在 Cron 任务中定期分析
0 */4 * * * /path/to/his-triage analyze /var/log/his/ --batch --format json --output /var/reports/his_triage_$(date +\%Y\%m\%d).json
```

## 输出示例

### 工单文本输出示例

```
==========================================
HIS接口错误归因分析报告
==========================================

【错误摘要】
源系统: LIS检验系统
目标系统: HIS主数据库
错误时间: 2026-03-30 10:25:13
错误代码: ERR_CONNECTION_REFUSED

【可能责任方】
1. 网络/基础设施团队（最可能）
2. HIS数据库管理员（次要）

【错误类别】
连接错误 - 目标系统拒绝连接

【建议排查顺序】
1. 检查HIS主数据库服务是否运行
2. 检查网络防火墙规则
3. 验证端口 1433 是否可达
4. 检查连接池是否已满

【建议工单内容】
标题: [紧急] LIS系统无法连接HIS数据库
描述: LIS检验系统（10.0.0.50）尝试连接HIS主数据库（10.0.0.100:1433）时被拒绝连接。
可能原因: 数据库服务未启动或网络策略限制。
建议操作: 请网络/DBA团队检查数据库服务状态和防火墙规则。
```

## 配置

### 环境变量

```bash
# Anthropic API Key（用于 LLM 归因，可选）
ANTHROPIC_API_KEY=sk-ant-xxxxx

# 使用 Mock 模式（无需 API Key）
HIS_TRIAGE_MOCK=true
```

## 开发

```bash
# 运行测试
pytest tests/

# 运行带覆盖率的测试
pytest tests/ --cov=lib --cov-report=html

# TypeScript 编译
npm run build
```

## 常见问题

**Q: 一定要使用 LLM 吗？**
A: 不必须。工具会先通过规则引擎匹配已知错误模式，只有无法匹配的才会调用 LLM。也可以通过 `--mock` 参数完全使用 Mock 模式进行测试。

**Q: 支持哪些日志格式？**
A: 目前支持 HL7 v2.x、XML（带命名空间）、JSON（单条或 JSON Lines）。如需支持其他格式，可以在 `lib/parsers/` 下添加新的解析器。

**Q: 如何添加新的错误模式？**
A: 在 `lib/engine/rules_engine.py` 中的 `ERROR_PATTERNS` 列表里添加新的 `ErrorPattern` 对象即可。

**Q: 如何提高 LLM 归因的准确性？**
A: 1) 确保日志内容完整，包含足够的上下文信息；2) 在提示词模板中调整归因逻辑；3) 对于常见错误，优先添加到规则引擎中。

**Q: 批量处理时支持哪些并行worker数？**
A: 建议 worker 数量设置为 CPU 核心数的 50%-75%。例如 4 核 CPU 使用 2-3 个 workers。注意：过多 workers 可能导致资源竞争反而降低性能。

**Q: 工具支持哪些操作系统？**
A: 支持 Linux、macOS 和 Windows。Python CLI 和 TypeScript CLI 在所有主流操作系统上均可运行。

**Q: 如何处理包含敏感信息的日志？**
A: 建议在正式环境中使用离线模式（--mock），或先对日志进行脱敏处理后再分析。工具本身不会上传任何数据到外部服务器。

**Q: 归因结果的可信度如何评估？**
A: 规则引擎匹配的结果会返回置信度评分（0-1）。LLM 归因结果也会标注置信度。推荐优先处理高置信度的结果，低置信度结果建议人工复核。

**Q: 如何对接其他 ITSM 系统？**
A: 使用 `--format json` 输出 JSON 格式，可通过脚本解析后调用 ITSM 系统的 API 创建工单。具体对接方式需根据各 ITSM 系统 API 文档实现。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
