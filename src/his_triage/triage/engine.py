"""
核心归因引擎

整合日志解析、规则匹配和LLM归因。
"""

import hashlib
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field

from his_triage.parsers import (
    AutoFormatDetector,
    HL7Parser,
    XmlLogParser,
    JsonLogParser,
)
from his_triage.engine import RulesEngine, MatchResult
from his_triage.llm import LLMClient, MockLLMClient, from_env, render_triage_prompt, TriageResult as LLMResult


@dataclass
class TriageResult:
    """归因结果数据类"""
    log_entry: Dict[str, Any]
    format_type: str
    rule_match: Optional[MatchResult] = None
    llm_result: Optional[LLMResult] = None
    final_category: str = ""
    final_responsibility: str = ""
    final_steps: List[str] = field(default_factory=list)
    ticket_text: str = ""
    used_llm: bool = False
    confidence: float = 0.0

    def to_dict(self) -> dict:
        return {
            'format_type': self.format_type,
            'rule_match': self.rule_match.pattern.name if self.rule_match else None,
            'llm_result': self.llm_result.to_dict() if self.llm_result else None,
            'final_category': self.final_category,
            'final_responsibility': self.final_responsibility,
            'final_steps': self.final_steps,
            'ticket_text': self.ticket_text,
            'used_llm': self.used_llm,
            'confidence': self.confidence,
        }


class TriageEngine:
    """
    核心归因引擎

    整合日志解析、规则匹配和LLM归因，实现分流逻辑：
    - 规则命中走规则（快速）
    - 未知错误走LLM（精确）
    """

    def __init__(
        self,
        mock_mode: bool = False,
        llm_client: Optional[LLMClient] = None,
    ):
        """
        初始化归因引擎。

        Args:
            mock_mode: 是否使用mock模式
            llm_client: 指定LLM客户端，优先级高于mock_mode
        """
        self.detector = AutoFormatDetector()
        self.hl7_parser = HL7Parser()
        self.xml_parser = XmlLogParser()
        self.json_parser = JsonLogParser()
        self.rules_engine = RulesEngine()

        if llm_client:
            self.llm_client = llm_client
        elif mock_mode:
            self.llm_client = MockLLMClient()
        else:
            self.llm_client = from_env()

        self._cache: Dict[str, TriageResult] = {}

    def triage_single(self, content: str) -> TriageResult:
        """
        归因单条日志。

        Args:
            content: 日志内容

        Returns:
            TriageResult 归因结果
        """
        # 检查缓存
        cache_key = self._make_cache_key(content)
        if cache_key in self._cache:
            cached_result = self._cache[cache_key]
            # 返回缓存结果，但更新 log_entry 以反映当前输入
            cached_result.log_entry = self._parse_content(content, cached_result.format_type)
            return cached_result

        # 检测格式
        format_type = self.detector.detect(content)

        # 解析日志
        log_entry = self._parse_content(content, format_type)

        # 规则匹配
        rule_match = self.rules_engine.match(content)

        # 如果规则命中，直接返回
        if rule_match and rule_match.confidence >= 0.7:
            result = TriageResult(
                log_entry=log_entry,
                format_type=format_type,
                rule_match=rule_match,
                final_category=rule_match.pattern.error_type,
                final_responsibility=rule_match.pattern.responsibility,
                final_steps=[f"步骤{i+1}: {s}" for i, s in enumerate(
                    self._get_default_steps(rule_match.pattern.error_type)
                )],
                confidence=rule_match.confidence,
            )
            result.ticket_text = self._format_simple_ticket(result, rule_match.pattern.description)
            # 缓存结果（用于规则命中的情况）
            self._cache[cache_key] = result
            return result

        # 未命中规则，调用LLM
        system_prompt, user_prompt = render_triage_prompt(
            log_content=content,
            format_type=format_type,
            source_system=log_entry.get('source_system', '未知'),
            target_system=log_entry.get('target_system', '未知'),
            error_code=log_entry.get('error_code', '未知'),
            timestamp=log_entry.get('timestamp', '未知'),
        )

        llm_result = self.llm_client.call_triage(system_prompt, user_prompt)

        result = TriageResult(
            log_entry=log_entry,
            format_type=format_type,
            rule_match=rule_match,
            llm_result=llm_result,
            final_category=llm_result.error_category,
            final_responsibility=llm_result.responsibility_party,
            final_steps=llm_result.triage_steps,
            confidence=llm_result.confidence,
            used_llm=True,
        )
        result.ticket_text = self._format_llm_ticket(result, llm_result)

        # 缓存LLM结果
        self._cache[cache_key] = result

        return result

    def _make_cache_key(self, content: str) -> str:
        """生成缓存key"""
        return hashlib.md5(content.encode('utf-8')).hexdigest()

    def triage_batch(self, contents: List[str]) -> List[TriageResult]:
        """批量归因"""
        return [self.triage_single(content) for content in contents]

    def get_stats(self, results: List[TriageResult]) -> Dict[str, Any]:
        """获取结果统计"""
        total = len(results)
        llm_count = sum(1 for r in results if r.used_llm)
        rule_count = total - llm_count

        category_stats: Dict[str, int] = {}
        responsibility_stats: Dict[str, int] = {}

        for r in results:
            if r.final_category:
                category_stats[r.final_category] = category_stats.get(r.final_category, 0) + 1
            if r.final_responsibility:
                responsibility_stats[r.final_responsibility] = responsibility_stats.get(r.final_responsibility, 0) + 1

        return {
            'total': total,
            'llm_count': llm_count,
            'rule_count': rule_count,
            'category_stats': category_stats,
            'responsibility_stats': responsibility_stats,
        }

    def _parse_content(self, content: str, format_type: str) -> Dict[str, Any]:
        """解析日志内容"""
        if format_type == 'hl7':
            msg = self.hl7_parser.parse(content)
            return {
                'source_system': msg.msh.get('source_system') if msg.msh else None,
                'target_system': msg.msh.get('target_system') if msg.msh else None,
                'error_code': msg.err.get('error_code') if msg.err else None,
                'error_message': msg.err.get('error_description') if msg.err else None,
                'timestamp': msg.msh.get('timestamp') if msg.msh else None,
                'raw': content,
            }
        elif format_type == 'xml':
            entries = self.xml_parser.parse(content)
            if entries:
                entry = entries[0]
                return {
                    'source_system': entry.source_system,
                    'target_system': entry.target_system,
                    'error_code': entry.error_code,
                    'error_message': entry.error_message,
                    'timestamp': entry.timestamp,
                    'raw': content,
                }
        elif format_type == 'json':
            entries = self.json_parser.parse(content)
            if entries:
                entry = entries[0]
                return entry.to_dict()
        else:
            return {'raw': content, 'format': 'plain'}

        return {'raw': content}

    def _get_default_steps(self, error_type: str) -> List[str]:
        """获取默认排查步骤"""
        steps_map = {
            'timeout': ['检查网络连通性', '检查防火墙规则', '检查目标服务状态', '查看连接超时设置'],
            'connection_refused': ['确认目标服务是否启动', '检查端口是否监听', '检查防火墙拦截'],
            'auth_failure': ['检查认证凭证', '检查认证服务状态', '确认权限配置'],
            'missing_field': ['查看缺失字段名', '联系上游系统确认', '检查字段映射'],
            'format_error': ['检查数据格式', '验证Schema', '对比接口文档'],
            'database_error': ['检查数据库连接', '查看SQL错误日志', '联系DBA'],
        }
        return steps_map.get(error_type, ['查看错误详情', '联系相关系统确认', '检查配置'])

    def _format_simple_ticket(self, result: TriageResult, description: str) -> str:
        """格式化简单工单（规则命中时）"""
        lines = [
            f"## 问题摘要",
            f"错误类型: {result.final_category}",
            f"可能责任方: {result.final_responsibility}",
            f"置信度: {result.confidence:.0%}",
            "",
            f"## 问题描述",
            f"{description}",
            "",
            "## 建议排查步骤",
        ]
        for step in result.final_steps:
            lines.append(f"- {step}")

        return '\n'.join(lines)

    def _format_llm_ticket(self, result: TriageResult, llm_result: LLMResult) -> str:
        """格式化LLM生成的工单"""
        tc = llm_result.ticket_content

        lines = [
            "## 问题摘要",
            f"错误类型: {llm_result.error_category}",
            f"可能责任方: {llm_result.responsibility_party}",
            f"置信度: {llm_result.confidence:.0%}",
            "",
            "## 详细描述",
            tc.get('description', ''),
            "",
            "## 可能原因",
        ]
        for cause in tc.get('possible_causes', []):
            lines.append(f"- {cause}")

        lines.extend([
            "",
            "## 建议操作",
        ])
        for action in tc.get('recommended_actions', []):
            lines.append(f"- {action}")

        lines.extend([
            "",
            f"**优先级**: {tc.get('priority', '中')}",
            f"**预计解决时间**: {tc.get('estimated_resolution_time', '待评估')}",
        ])

        if llm_result.analysis_notes:
            lines.extend([
                "",
                "## 分析备注",
                llm_result.analysis_notes,
            ])

        return '\n'.join(lines)
