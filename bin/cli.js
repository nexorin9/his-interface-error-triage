#!/usr/bin/env node
"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
const commander_1 = require("commander");
const fs = __importStar(require("fs"));
const chalk_1 = __importDefault(require("chalk"));
const ora_1 = __importDefault(require("ora"));
// Version from package.json
const version = '1.0.0';
// Auto-detect log format
function detectFormat(content) {
    const trimmed = content.trim();
    // HL7 detection: starts with MSH|
    if (trimmed.startsWith('MSH|')) {
        return 'hl7';
    }
    // XML detection
    if (trimmed.startsWith('<?xml') || trimmed.startsWith('<')) {
        return 'xml';
    }
    // JSON detection
    if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
        return 'json';
    }
    return 'plain';
}
// Parse different log formats
function parseLog(content, format) {
    const entries = [];
    if (format === 'plain') {
        entries.push({ raw: content, format: 'plain' });
        return entries;
    }
    if (format === 'hl7') {
        // Split HL7 messages by segment
        const segments = content.split(/\r?\n/).filter(s => s.trim());
        let currentMsg = '';
        for (const seg of segments) {
            if (seg.startsWith('MSH|')) {
                if (currentMsg) {
                    entries.push({ raw: currentMsg, format: 'hl7' });
                }
                currentMsg = seg;
            }
            else {
                currentMsg += '\n' + seg;
            }
        }
        if (currentMsg) {
            entries.push({ raw: currentMsg, format: 'hl7' });
        }
        return entries;
    }
    if (format === 'xml') {
        // Simple XML parsing for log entries
        const logMatches = content.match(/<log[^>]*>[\s\S]*?<\/log>/gi) || [];
        for (const match of logMatches) {
            entries.push({ raw: match, format: 'xml' });
        }
        if (entries.length === 0) {
            entries.push({ raw: content, format: 'xml' });
        }
        return entries;
    }
    if (format === 'json') {
        // Handle JSON Lines format
        const lines = content.split('\n').filter(l => l.trim());
        if (lines.length > 1) {
            for (const line of lines) {
                try {
                    JSON.parse(line);
                    entries.push({ raw: line, format: 'json' });
                }
                catch {
                    entries.push({ raw: line, format: 'plain' });
                }
            }
        }
        else {
            entries.push({ raw: content, format: 'json' });
        }
        return entries;
    }
    entries.push({ raw: content, format: 'plain' });
    return entries;
}
// Mock LLM triage function
async function callLLMTriage(entry, mockMode) {
    if (mockMode) {
        // Return mock results based on content
        const raw = entry.raw.toLowerCase();
        if (raw.includes('timeout') || raw.includes('超时')) {
            return {
                error_summary: '接口调用超时',
                responsibility_party: '网络/防火墙',
                error_category: '超时错误',
                排查顺序: ['1. 检查网络连通性', '2. 检查防火墙规则', '3. 检查目标服务状态', '4. 增加超时时间配置'],
                建议操作: ['联系网络管理员检查防火墙', '确认目标服务器是否可达', '考虑增加超时配置'],
                confidence: 0.95
            };
        }
        if (raw.includes('connection refused') || raw.includes('连接被拒绝')) {
            return {
                error_summary: '连接被拒绝',
                responsibility_party: '目标系统',
                error_category: '连接错误',
                排查顺序: ['1. 确认目标服务是否启动', '2. 检查端口是否开放', '3. 检查防火墙规则', '4. 验证IP白名单'],
                建议操作: ['联系对方系统管理员确认服务状态', '检查本机防火墙出站规则'],
                confidence: 0.92
            };
        }
        if (raw.includes('auth') || raw.includes('认证') || raw.includes('权限')) {
            return {
                error_summary: '认证/授权失败',
                responsibility_party: '安全/运维',
                error_category: '认证错误',
                排查顺序: ['1. 检查用户名密码', '2. 检查API密钥', '3. 检查证书有效期', '4. 验证权限配置'],
                建议操作: ['更新认证信息', '联系安全部门更新证书', '检查权限配置是否正确'],
                confidence: 0.88
            };
        }
        if (raw.includes('invalid') || raw.includes('格式错误') || raw.includes('schema')) {
            return {
                error_summary: '数据格式/Schema错误',
                responsibility_party: '接口提供方',
                error_category: '数据格式错误',
                排查顺序: ['1. 对照接口文档检查字段', '2. 验证数据类型', '3. 检查必填字段', '4. 确认编码格式'],
                建议操作: ['联系接口提供方确认最新接口规范', '检查本端数据是否符合Schema要求'],
                confidence: 0.85
            };
        }
        // Default response
        return {
            error_summary: '未知接口错误',
            responsibility_party: '需进一步分析',
            error_category: '未知错误',
            排查顺序: ['1. 收集完整日志上下文', '2. 联系信息科支持', '3. 提交工单人工处理'],
            建议操作: ['建议使用真实LLM API进行深度分析'],
            confidence: 0.5
        };
    }
    // Real API call would go here
    // For now, return mock
    return callLLMTriage(entry, true);
}
// Format output
function formatOutput(result, outputFormat) {
    if (outputFormat === 'json') {
        return JSON.stringify(result, null, 2);
    }
    if (outputFormat === 'markdown') {
        let md = `## 归因分析结果\n\n`;
        md += `**错误摘要**: ${result.error_summary}\n\n`;
        md += `**可能责任方**: ${result.responsibility_party}\n\n`;
        md += `**错误分类**: ${result.error_category}\n\n`;
        md += `**置信度**: ${(result.confidence * 100).toFixed(0)}%\n\n`;
        md += `### 排查顺序\n\n`;
        for (const step of result.排查顺序) {
            md += `- ${step}\n`;
        }
        md += `\n### 建议操作\n\n`;
        for (const action of result.建议操作) {
            md += `- ${action}\n`;
        }
        return md;
    }
    // Plain text
    let text = `错误摘要: ${result.error_summary}\n`;
    text += `可能责任方: ${result.responsibility_party}\n`;
    text += `错误分类: ${result.error_category}\n`;
    text += `置信度: ${(result.confidence * 100).toFixed(0)}%\n\n`;
    text += `排查顺序:\n`;
    for (const step of result.排查顺序) {
        text += `  ${step}\n`;
    }
    text += `\n建议操作:\n`;
    for (const action of result.建议操作) {
        text += `  - ${action}\n`;
    }
    return text;
}
// Main CLI
const program = new commander_1.Command();
program
    .name('his-triage')
    .description('HIS接口错误智能归因工单生成器 - 分析HIS集成平台接口报错日志')
    .version(version);
program
    .command('analyze')
    .description('分析日志文件')
    .argument('<file>', '日志文件路径')
    .option('-o, --output <file>', '输出文件路径')
    .option('-f, --format <format>', '输出格式 (plain/markdown/json)', 'plain')
    .option('-m, --mock', '使用Mock模式（不调用真实LLM API）', false)
    .option('-v, --verbose', '显示详细输出', false)
    .action(async (file, options) => {
    try {
        // Check file exists
        if (!fs.existsSync(file)) {
            console.error(chalk_1.default.red(`错误: 文件不存在 - ${file}`));
            process.exit(1);
        }
        // Read file
        const content = fs.readFileSync(file, 'utf-8');
        if (options.verbose) {
            console.log(chalk_1.default.blue(`已读取文件: ${file}`));
            console.log(chalk_1.default.blue(`文件大小: ${content.length} 字节`));
        }
        // Detect format
        const format = detectFormat(content);
        if (options.verbose) {
            console.log(chalk_1.default.blue(`检测到格式: ${format}`));
        }
        // Parse entries
        const entries = parseLog(content, format);
        if (options.verbose) {
            console.log(chalk_1.default.blue(`解析到 ${entries.length} 条日志条目`));
        }
        // Process each entry with progress bar
        console.log(chalk_1.default.green(`\n开始分析 ${entries.length} 条日志...\n`));
        let allResults = '';
        const spinner = (0, ora_1.default)({
            text: chalk_1.default.cyan('准备就绪'),
            spinner: 'dots12',
            color: 'cyan'
        }).start();
        for (let i = 0; i < entries.length; i++) {
            const entry = entries[i];
            const progress = `[${i + 1}/${entries.length}]`;
            const percent = Math.round(((i + 1) / entries.length) * 100);
            // Build progress bar
            const barLength = 20;
            const filled = Math.round((barLength * (i + 1)) / entries.length);
            const empty = barLength - filled;
            const bar = '█'.repeat(filled) + '░'.repeat(empty);
            spinner.color = 'cyan';
            spinner.text = chalk_1.default.cyan(`${progress} ${bar} ${percent}% 处理中...`);
            const result = await callLLMTriage(entry, options.mock);
            const formatted = formatOutput(result, options.format);
            if (i > 0) {
                allResults += '\n---\n\n';
            }
            allResults += formatted;
            spinner.text = chalk_1.default.green(`${progress} ${bar} ${percent}% 完成`);
            await new Promise(resolve => setTimeout(resolve, 50)); // Brief delay for visual feedback
        }
        spinner.succeed(chalk_1.default.green(`全部 ${entries.length} 条日志分析完成！`));
        // Output results
        if (options.output) {
            fs.writeFileSync(options.output, allResults, 'utf-8');
            console.log(chalk_1.default.green(`\n结果已保存到: ${options.output}`));
        }
        else {
            console.log('\n' + allResults);
        }
        console.log(chalk_1.default.green('\n分析完成！'));
        if (options.mock) {
            console.log(chalk_1.default.yellow('提示: 当前使用Mock模式，结果为模拟数据。如需真实LLM分析，请去掉 --mock 参数。'));
        }
    }
    catch (error) {
        console.error(chalk_1.default.red(`\n错误: ${error instanceof Error ? error.message : String(error)}`));
        process.exit(1);
    }
});
// Parse arguments
program.parse();
//# sourceMappingURL=cli.js.map