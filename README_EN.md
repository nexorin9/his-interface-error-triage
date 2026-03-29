# HIS Interface Error Intelligent Triage Ticket Generator

Analyzes HIS integration platform interface error logs, uses LLM to automatically classify errors by "business semantics + likely responsible party + suggested troubleshooting order", and generates ticket descriptions ready to paste into ITSM, reducing manual communication costs for the IT department and speeding up interface fault location.

## Project Overview

This tool helps hospital IT departments quickly process interface error logs from HIS (Hospital Information System) integration platforms. Through intelligent analysis, it automatically classifies error types, identifies likely responsible parties, and generates standardized ticket descriptions.

### Core Features

- **Multi-format Log Parsing**: Supports HL7, XML, and JSON common HIS interface log formats
- **Intelligent Error Attribution**: Rule-based fast matching + LLM deep analysis
- **Automatic Ticket Generation**: Outputs standardized ticket descriptions ready to paste into ITSM systems
- **Batch Processing**: Supports batch analysis of all log files in a directory

## Technical Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      CLI Entry                           │
│         (Python CLI + TypeScript CLI Wrapper)           │
└───────────────────────┬─────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────┐
│                   TriageEngine Triage Attribution         │
│  ┌─────────────┐  ┌─────────────┐  ┌────────────────┐  │
│  │   Parsers   │→ │Rules Engine │→ │ LLM Attribution│  │
│  │             │  │             │  │    (Optional)   │  │
│  └─────────────┘  └─────────────┘  └────────────────┘  │
└───────────────────────┬─────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────┐
│               TicketFormatter                             │
│      (Plain / Markdown / JSON three output formats)      │
└─────────────────────────────────────────────────────────┘
```

### Directory Structure

```
his-interface-error-triage/
├── bin/               # TypeScript CLI entry point
├── lib/               # Python core library
│   ├── parsers/       # Log parsers (HL7/XML/JSON)
│   ├── engine/        # Rules engine
│   ├── llm/           # LLM wrapper
│   ├── triage/        # Attribution logic
│   └── formatters/    # Ticket formatter
├── src/               # Python CLI entry point
├── data/              # Sample log data
└── tests/             # Unit tests
```

## Installation

### Requirements

- **Python**: 3.8 or higher
- **Node.js**: 14.0.0 or higher
- **npm**: 6.0.0 or higher (installed with Node.js)

### Installation Steps

#### 1. Clone the Project

```bash
git clone <repository-url>
cd his-interface-error-triage
```

#### 2. Install Python Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or venv\Scripts\activate  # Windows

# Install project
pip install -e .
```

#### 3. Install Node.js Dependencies

```bash
npm install
```

#### 4. Verify Installation

```bash
# Verify Python CLI
his-triage --help

# Verify TypeScript CLI
npx his-triage --help
```

### Optional: Configure API Key

To use LLM deep analysis, configure the Anthropic API Key:

```bash
# Linux/Mac
export ANTHROPIC_API_KEY=sk-ant-xxxxx

# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="sk-ant-xxxxx"
```

Or use the `--mock` parameter for testing without configuring an API Key.

## Usage

### Basic Usage

#### Analyze a Single Log File

```bash
# Python CLI - auto-detect format
python -m his_triage data/sample_json.log

# TypeScript CLI
npx his-triage analyze data/sample_json.log
```

The tool automatically detects the log format (HL7/XML/JSON) and analyzes it.

#### Using Mock Mode (No API Key Required)

Mock mode uses preset rules to return attribution results, suitable for testing or offline environments:

```bash
# Python CLI
python -m his_triage data/sample_json.log --mock

# TypeScript CLI
npx his-triage analyze data/sample_json.log --mock
```

#### Specify Output Format

Three output formats are supported: `plain`, `markdown`, `json`:

```bash
# Python CLI
python -m his_triage data/sample_json.log --format markdown --output result.md
python -m his_triage data/sample_json.log --format json --output result.json

# TypeScript CLI
npx his-triage analyze data/sample_json.log --format markdown --output result.md
npx his-triage analyze data/sample_json.log --format json --output result.json
```

#### Batch Processing

Batch analyze all log files in a directory:

```bash
# Python CLI - using wildcard
python -m his_triage data/*.log

# Python CLI - using --batch parameter
python -m his_triage data/ --batch

# TypeScript CLI - serial processing
npx his-triage analyze data/ --batch

# TypeScript CLI - parallel processing (4 workers)
npx his-triage analyze data/ --batch --workers 4
```

#### Verbose Output Mode

Use `--verbose` to see detailed analysis process:

```bash
# Python CLI
python -m his_triage data/sample_json.log --mock --verbose

# TypeScript CLI
npx his-triage analyze data/sample_json.log --mock --verbose
```

#### Read from Standard Input

Support piping log content:

```bash
cat data/sample_json.log | python -m his_triage --mock
```

### Output Format Description

#### Plain Format

Suitable for direct copy to IT Service Management systems (ITSM) or sending via email:

```
==========================================
HIS Interface Error Attribution Analysis Report
==========================================

【Error Summary】
...

【Likely Responsible Party】
...

【Error Category】
...

【Suggested Troubleshooting Order】
...

【Suggested Ticket Content】
...
```

#### Markdown Format

Suitable for generating report documents or using in internal Wikis:

```markdown
## Error Summary

| Field | Value |
|------|-----|
| Source System | ... |
| Target System | ... |
...

## Suggested Troubleshooting Order

1. Step one
2. Step two
...
```

#### JSON Format

Suitable for program integration or further processing:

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

### Usage Scenario Examples

#### Scenario 1: Handling LIS System Interface Errors

```bash
# Analyze LIS inspection system logs
npx his-triage analyze data/lis_interface_error.log --format markdown --output lis_ticket.md

# View results
cat lis_ticket.md
```

#### Scenario 2: Batch Inspection of Multiple Interface Logs

```bash
# Analyze all logs in data/interfaces/
npx his-triage analyze data/interfaces/ --batch --workers 4 --format json --output batch_report.json
```

#### Scenario 3: Integration into Existing Operations Process

```bash
# Periodic analysis in Cron tasks
0 */4 * * * /path/to/his-triage analyze /var/log/his/ --batch --format json --output /var/reports/his_triage_$(date +\%Y\%m\%d).json
```

## Output Examples

### Ticket Text Output Example

```
==========================================
HIS Interface Error Attribution Analysis Report
==========================================

【Error Summary】
Source System: LIS Inspection System
Target System: HIS Main Database
Error Time: 2026-03-30 10:25:13
Error Code: ERR_CONNECTION_REFUSED

【Likely Responsible Party】
1. Network/Infrastructure Team (Most Likely)
2. HIS Database Administrator (Secondary)

【Error Category】
Connection Error - Target System Refused Connection

【Suggested Troubleshooting Order】
1. Check if HIS main database service is running
2. Check network firewall rules
3. Verify port 1433 is reachable
4. Check if connection pool is full

【Suggested Ticket Content】
Title: [Urgent] LIS System Cannot Connect to HIS Database
Description: LIS inspection system (10.0.0.50) was refused when trying to connect to HIS main database (10.0.0.100:1433).
Possible Cause: Database service not started or network policy restriction.
Recommended Action: Please have network/DBA team check database service status and firewall rules.
```

## Configuration

### Environment Variables

```bash
# Anthropic API Key (for LLM attribution, optional)
ANTHROPIC_API_KEY=sk-ant-xxxxx

# Use Mock mode (no API Key required)
HIS_TRIAGE_MOCK=true
```

## Development

```bash
# Run tests
pytest tests/

# Run tests with coverage
pytest tests/ --cov=lib --cov-report=html

# TypeScript compilation
npm run build
```

## FAQ

**Q: Is LLM required?**
A: No. The tool first matches known error patterns through the rules engine, and only calls LLM for unmatched errors. You can also use `--mock` mode for complete testing.

**Q: What log formats are supported?**
A: Currently supports HL7 v2.x, XML (with namespaces), JSON (single or JSON Lines). To support other formats, add new parsers under `lib/parsers/`.

**Q: How to add new error patterns?**
A: Add new `ErrorPattern` objects to the `ERROR_PATTERNS` list in `lib/engine/rules_engine.py`.

**Q: How to improve LLM attribution accuracy?**
A: 1) Ensure log content is complete with sufficient context; 2) Adjust attribution logic in the prompt template; 3) For common errors, prioritize adding them to the rules engine.

**Q: How many parallel workers are supported for batch processing?**
A: Recommended worker count is 50%-75% of CPU core count. For example, a 4-core CPU uses 2-3 workers. Note: Too many workers may cause resource contention and reduce performance instead.

**Q: What operating systems are supported?**
A: Supports Linux, macOS, and Windows. Both Python CLI and TypeScript CLI run on all major operating systems.

**Q: How to handle logs containing sensitive information?**
A: It is recommended to use offline mode (`--mock`) in production environments, or desensitize logs before analysis. The tool itself does not upload any data to external servers.

**Q: How to evaluate attribution result confidence?**
A: Rules engine matches return a confidence score (0-1). LLM attribution results also include confidence levels. It is recommended to prioritize high-confidence results; low-confidence results suggest manual review.

**Q: How to integrate with other ITSM systems?**
A: Use `--format json` to output JSON format, which can be parsed by scripts and then call the ITSM system API to create tickets. Specific integration depends on each ITSM system's API documentation.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
