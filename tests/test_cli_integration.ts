/**
 * CLI Integration Tests
 *
 * Tests TypeScript CLI and Python core complete interaction,
 * including normal flow and error handling.
 */

import { execSync, spawnSync } from 'child_process';
import * as fs from 'fs';
import * as path from 'path';

const CLI_PATH = path.join(__dirname, '..', 'bin', 'cli.js');
const DATA_DIR = path.join(__dirname, '..', 'data');

function runCli(args: string[], options?: { input?: string; expectError?: boolean }): { stdout: string; stderr: string; status: number } {
  try {
    const result = spawnSync('node', [CLI_PATH, ...args], {
      encoding: 'utf-8',
      input: options?.input,
      stdio: ['pipe', 'pipe', 'pipe'],
      timeout: 30000,
    });
    return {
      stdout: result.stdout || '',
      stderr: result.stderr || '',
      status: result.status || 0,
    };
  } catch (error: any) {
    return {
      stdout: error.stdout || '',
      stderr: error.stderr || '',
      status: error.status || 1,
    };
  }
}

describe('CLI Integration Tests', () => {
  describe('his-triage --help', () => {
    it('should display help information', () => {
      const result = runCli(['--help']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('his-triage');
      expect(result.stdout).toContain('HIS接口错误智能归因');
      expect(result.stdout).toContain('analyze');
    });

    it('should display version information', () => {
      const result = runCli(['--version']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('1.0.0');
    });
  });

  describe('his-triage analyze --help', () => {
    it('should display analyze subcommand help', () => {
      const result = runCli(['analyze', '--help']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('分析日志文件');
      expect(result.stdout).toContain('--format');
      expect(result.stdout).toContain('--mock');
      expect(result.stdout).toContain('--output');
      expect(result.stdout).toContain('--verbose');
    });
  });

  describe('his-triage analyze data/sample_json.log', () => {
    it('should analyze JSON log file with plain format', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_json.log');
      const result = runCli(['analyze', sampleFile, '--mock']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('错误摘要');
      expect(result.stdout).toContain('可能责任方');
      expect(result.stdout).toContain('排查顺序');
      expect(result.stdout).toContain('分析完成');
    });

    it('should analyze JSON log file with markdown format', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_json.log');
      const result = runCli(['analyze', sampleFile, '--mock', '--format', 'markdown']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('## 归因分析结果');
      expect(result.stdout).toContain('**错误摘要**');
      expect(result.stdout).toContain('**可能责任方**');
      expect(result.stdout).toContain('### 排查顺序');
    });

    it('should analyze JSON log file with json format', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_json.log');
      const result = runCli(['analyze', sampleFile, '--mock', '--format', 'json']);
      expect(result.status).toBe(0);
      // Output contains progress text, check that JSON appears in output
      // The output will have "开始分析 X 条日志..." before the JSON
      const hasJsonContent = result.stdout.includes('"error_summary"') ||
                             result.stdout.includes('error_summary');
      expect(hasJsonContent).toBe(true);
    });

    it('should analyze JSON log file with verbose output', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_json.log');
      const result = runCli(['analyze', sampleFile, '--mock', '--verbose']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('已读取文件');
      expect(result.stdout).toContain('检测到格式');
      expect(result.stdout).toContain('解析到');
      expect(result.stdout).toContain('开始分析');
    });
  });

  describe('his-triage analyze data/sample_hl7.log', () => {
    it('should analyze HL7 log file with mock mode', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_hl7.log');
      const result = runCli(['analyze', sampleFile, '--mock']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('错误摘要');
      expect(result.stdout).toContain('可能责任方');
    });

    it('should analyze HL7 log file and write to output file', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_hl7.log');
      const outputFile = '/tmp/hl7_result.md';

      // Clean up output file if exists
      if (fs.existsSync(outputFile)) {
        fs.unlinkSync(outputFile);
      }

      const result = runCli(['analyze', sampleFile, '--mock', '--output', outputFile]);
      expect(result.status).toBe(0);

      // Verify output file was created and contains expected content
      expect(fs.existsSync(outputFile)).toBe(true);
      const outputContent = fs.readFileSync(outputFile, 'utf-8');
      expect(outputContent).toContain('错误摘要');
      expect(outputContent).toContain('可能责任方');

      // Clean up
      if (fs.existsSync(outputFile)) {
        fs.unlinkSync(outputFile);
      }
    });

    it('should analyze HL7 log file with markdown format', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_hl7.log');
      const result = runCli(['analyze', sampleFile, '--mock', '--format', 'markdown']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('## 归因分析结果');
      expect(result.stdout).toContain('**错误摘要**');
    });
  });

  describe('his-triage analyze data/sample_xml.log', () => {
    it('should analyze XML log file', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_xml.log');
      const result = runCli(['analyze', sampleFile, '--mock']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('错误摘要');
      expect(result.stdout).toContain('分析完成');
    });

    it('should analyze XML log file with json format', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_xml.log');
      const result = runCli(['analyze', sampleFile, '--mock', '--format', 'json']);
      expect(result.status).toBe(0);
      // Output contains progress text, check that JSON appears in output
      const hasJsonContent = result.stdout.includes('"error_summary"') ||
                             result.stdout.includes('error_summary');
      expect(hasJsonContent).toBe(true);
    });
  });

  describe('Error handling', () => {
    it('should handle non-existent file gracefully', () => {
      const result = runCli(['analyze', '/non/existent/file.log', '--mock']);
      expect(result.status).toBe(1);
      expect(result.stderr).toContain('文件不存在');
    });

    it('should handle empty file gracefully', () => {
      const emptyFile = '/tmp/empty_test.log';
      fs.writeFileSync(emptyFile, '', 'utf-8');

      const result = runCli(['analyze', emptyFile, '--mock']);
      expect(result.status).toBe(0);

      // Clean up
      if (fs.existsSync(emptyFile)) {
        fs.unlinkSync(emptyFile);
      }
    });

    it('should handle invalid format option gracefully', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_json.log');
      // commander defaults to 'plain' format when invalid value is provided
      const result = runCli(['analyze', sampleFile, '--mock', '--format', 'invalid']);
      expect(result.status).toBe(0);
      // Should still produce output (default plain format)
      expect(result.stdout).toContain('错误摘要');
    });

    it('should handle plain text log file', () => {
      const plainFile = '/tmp/plain_test.log';
      fs.writeFileSync(plainFile, 'This is a plain text error log with timeout issue', 'utf-8');

      const result = runCli(['analyze', plainFile, '--mock']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('错误摘要');

      // Clean up
      if (fs.existsSync(plainFile)) {
        fs.unlinkSync(plainFile);
      }
    });
  });

  describe('Batch processing simulation', () => {
    it('should process multiple log files sequentially', () => {
      const jsonFile = path.join(DATA_DIR, 'sample_json.log');
      const hl7File = path.join(DATA_DIR, 'sample_hl7.log');

      const result1 = runCli(['analyze', jsonFile, '--mock', '--format', 'plain']);
      const result2 = runCli(['analyze', hl7File, '--mock', '--format', 'plain']);

      expect(result1.status).toBe(0);
      expect(result2.status).toBe(0);
      expect(result1.stdout).toContain('分析完成');
      expect(result2.stdout).toContain('分析完成');
    });
  });

  describe('Mock mode verification', () => {
    it('should display mock mode hint when using --mock', () => {
      const sampleFile = path.join(DATA_DIR, 'sample_json.log');
      const result = runCli(['analyze', sampleFile, '--mock']);
      expect(result.status).toBe(0);
      expect(result.stdout).toMatch(/Mock|mock/);
    });

    it('should process timeout error correctly in mock mode', () => {
      const timeoutFile = '/tmp/timeout_test.log';
      fs.writeFileSync(timeoutFile, '{"errorMessage": "Connection timeout after 30 seconds"}', 'utf-8');

      const result = runCli(['analyze', timeoutFile, '--mock']);
      expect(result.status).toBe(0);
      expect(result.stdout).toContain('超时');

      // Clean up
      if (fs.existsSync(timeoutFile)) {
        fs.unlinkSync(timeoutFile);
      }
    });

    it('should process connection refused error correctly in mock mode', () => {
      const connRefusedFile = '/tmp/conn_refused_test.log';
      fs.writeFileSync(connRefusedFile, '{"errorMessage": "Connection refused by remote host"}', 'utf-8');

      const result = runCli(['analyze', connRefusedFile, '--mock']);
      expect(result.status).toBe(0);
      expect(result.stdout).toMatch(/连接|拒绝/);

      // Clean up
      if (fs.existsSync(connRefusedFile)) {
        fs.unlinkSync(connRefusedFile);
      }
    });
  });
});