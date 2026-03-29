"""
规则引擎模块

通过正则和关键字快速分类已知错误模式。
"""

from dataclasses import dataclass
from typing import Optional, List
import regex


@dataclass
class ErrorPattern:
    """错误模式定义"""
    name: str
    regex: str
    keywords: List[str]
    error_type: str
    responsibility: str
    triage_order: int
    description: str = ""


@dataclass
class MatchResult:
    """匹配结果"""
    pattern: ErrorPattern
    confidence: float  # 0.0 - 1.0
    matched_text: str


class RulesEngine:
    """
    规则引擎 - 已知错误模式匹配
    """

    # 预置错误模式库
    DEFAULT_PATTERNS = [
        ErrorPattern(
            name="连接超时",
            regex=r"(timeout|timed?\s*out|连接超时|超时)",
            keywords=["timeout", "timed out", "连接超时", "超时"],
            error_type="timeout",
            responsibility="网络/防火墙",
            triage_order=1,
            description="连接或响应超时"
        ),
        ErrorPattern(
            name="连接被拒绝",
            regex=r"(connection\s*refused|ECONNREFUSED|连接被拒绝|拒绝连接)",
            keywords=["connection refused", "ECONNREFUSED", "连接被拒绝", "拒绝连接"],
            error_type="connection_refused",
            responsibility="目标服务/防火墙",
            triage_order=1,
            description="连接被远程拒绝"
        ),
        ErrorPattern(
            name="认证失败",
            regex=r"(auth.*fail|unauthorized|401|403|认证失败|认证错误|authentication)",
            keywords=["auth fail", "unauthorized", "401", "403", "认证失败"],
            error_type="auth_failure",
            responsibility="身份认证系统",
            triage_order=2,
            description="身份认证失败"
        ),
        ErrorPattern(
            name="字段缺失",
            regex=r"(missing\s*field|required\s*field|null.*field|字段缺失|缺少字段|is null)",
            keywords=["missing field", "required field", "字段缺失", "缺少字段"],
            error_type="missing_field",
            responsibility="上游系统/数据提供方",
            triage_order=3,
            description="必填字段缺失"
        ),
        ErrorPattern(
            name="格式错误",
            regex=r"(invalid\s*format|format.*error|malformed|格式错误|格式异常|parser.*error)",
            keywords=["invalid format", "format error", "格式错误", "格式异常"],
            error_type="format_error",
            responsibility="上游系统/数据提供方",
            triage_order=3,
            description="数据格式不正确"
        ),
        ErrorPattern(
            name="数据库错误",
            regex=r"(database\s*error|sql.*error|db.*error|ORA-\d+|数据库错误|数据库异常)",
            keywords=["database error", "sql error", "ORA-", "数据库错误"],
            error_type="database_error",
            responsibility="数据库/DBA",
            triage_order=2,
            description="数据库操作异常"
        ),
        ErrorPattern(
            name="HL7消息错误",
            regex=r"(HL7|MSH|PID|ERR|hl7.*error|ack.*error)",
            keywords=["HL7", "MSH|", "ACK", "hl7 error"],
            error_type="hl7_error",
            responsibility="HIS/集成平台",
            triage_order=2,
            description="HL7消息格式或内容错误"
        ),
        ErrorPattern(
            name="XML解析错误",
            regex=r"(xml.*error|xml.*parse|SAXParse|元素错误|XML解析)",
            keywords=["XML", "xml error", "SAXParse", "XML解析"],
            error_type="xml_error",
            responsibility="HIS/集成平台",
            triage_order=2,
            description="XML格式或解析错误"
        ),
        ErrorPattern(
            name="网络不可达",
            regex=r"(network\s*unreachable|no\s*route\s*to\s*host|ENETUNREACH|网络不可达)",
            keywords=["network unreachable", "no route", "ENETUNREACH", "网络不可达"],
            error_type="network_unreachable",
            responsibility="网络/防火墙",
            triage_order=1,
            description="网络路径不可达"
        ),
        ErrorPattern(
            name="服务未找到",
            regex=r"(service\s*not\s*found|404|not\s*found|服务未找到| endpoint)",
            keywords=["404", "not found", "service not found", "服务未找到"],
            error_type="service_not_found",
            responsibility="目标服务/URL配置",
            triage_order=2,
            description="目标服务不存在"
        ),
    ]

    def __init__(self, patterns: Optional[List[ErrorPattern]] = None):
        """
        初始化规则引擎。

        Args:
            patterns: 自定义错误模式列表，如果为None则使用默认模式
        """
        self.patterns = patterns or self.DEFAULT_PATTERNS
        self._compile_regexes()

    def _compile_regexes(self):
        """预编译正则表达式"""
        for pattern in self.patterns:
            try:
                pattern._compiled = regex.compile(pattern.regex, regex.IGNORECASE)
            except regex.error:
                # 如果正则编译失败，使用简单关键字匹配
                pattern._compiled = None

    def match(self, text: str) -> Optional[MatchResult]:
        """
        匹配错误模式。

        Args:
            text: 待匹配的日志文本

        Returns:
            匹配结果，如果未匹配则返回None
        """
        best_result: Optional[MatchResult] = None
        best_confidence = 0.0

        for pattern in self.patterns:
            confidence = self._calculate_confidence(text, pattern)
            if confidence > best_confidence:
                best_confidence = confidence
                matched_text = ""
                if pattern._compiled:
                    m = pattern._compiled.search(text)
                    if m:
                        matched_text = m.group(0)
                else:
                    # 简单关键字匹配
                    for kw in pattern.keywords:
                        if kw.lower() in text.lower():
                            matched_text = kw
                            break

                if best_confidence > 0:
                    best_result = MatchResult(
                        pattern=pattern,
                        confidence=best_confidence,
                        matched_text=matched_text
                    )

        return best_result

    def _calculate_confidence(self, text: str, pattern: ErrorPattern) -> float:
        """
        计算匹配置信度。

        Returns:
            0.0 - 1.0 的置信度分数
        """
        text_lower = text.lower()
        score = 0.0

        # 正则匹配得分高
        if hasattr(pattern, '_compiled') and pattern._compiled:
            if pattern._compiled.search(text):
                score += 0.7

        # 关键字匹配
        matched_kw_count = 0
        for kw in pattern.keywords:
            if kw.lower() in text_lower:
                matched_kw_count += 1

        if pattern.keywords:
            kw_score = matched_kw_count / len(pattern.keywords)
            score += kw_score * 0.3

        return min(score, 1.0)

    def match_batch(self, texts: List[str]) -> List[Optional[MatchResult]]:
        """批量匹配"""
        return [self.match(text) for text in texts]
