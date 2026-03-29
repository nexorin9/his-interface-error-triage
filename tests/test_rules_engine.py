"""
规则引擎单元测试

测试已知错误模式的匹配和置信度评分。
"""

import pytest
import sys
import os

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from his_triage.engine.rules_engine import (
    ErrorPattern,
    MatchResult,
    RulesEngine,
)


class TestErrorPattern:
    """ErrorPattern 数据类测试"""

    def test_error_pattern_creation(self):
        """测试 ErrorPattern 创建"""
        pattern = ErrorPattern(
            name="测试错误",
            regex=r"test.*error",
            keywords=["test", "error"],
            error_type="test_error",
            responsibility="测试系统",
            triage_order=1,
            description="测试错误描述"
        )
        assert pattern.name == "测试错误"
        assert pattern.error_type == "test_error"
        assert pattern.responsibility == "测试系统"
        assert pattern.triage_order == 1
        assert pattern.description == "测试错误描述"

    def test_error_pattern_default_description(self):
        """测试 ErrorPattern 默认描述"""
        pattern = ErrorPattern(
            name="测试错误",
            regex=r"test",
            keywords=["test"],
            error_type="test",
            responsibility="测试",
            triage_order=1
        )
        assert pattern.description == ""


class TestMatchResult:
    """MatchResult 数据类测试"""

    def test_match_result_creation(self):
        """测试 MatchResult 创建"""
        pattern = ErrorPattern(
            name="超时错误",
            regex=r"timeout",
            keywords=["timeout"],
            error_type="timeout",
            responsibility="网络",
            triage_order=1
        )
        result = MatchResult(
            pattern=pattern,
            confidence=0.85,
            matched_text="timeout occurred"
        )
        assert result.pattern.name == "超时错误"
        assert result.confidence == 0.85
        assert result.matched_text == "timeout occurred"


class TestRulesEngine:
    """RulesEngine 测试"""

    def test_engine_initialization(self):
        """测试引擎初始化"""
        engine = RulesEngine()
        assert len(engine.patterns) > 0
        assert all(hasattr(p, '_compiled') for p in engine.patterns)

    def test_custom_patterns(self):
        """测试自定义模式"""
        custom_patterns = [
            ErrorPattern(
                name="自定义错误",
                regex=r"custom.*error",
                keywords=["custom", "error"],
                error_type="custom_error",
                responsibility="自定义系统",
                triage_order=1
            )
        ]
        engine = RulesEngine(patterns=custom_patterns)
        assert len(engine.patterns) == 1
        assert engine.patterns[0].name == "自定义错误"

    def test_match_timeout(self):
        """测试超时错误匹配"""
        engine = RulesEngine()
        result = engine.match("Connection timeout after 30 seconds")
        assert result is not None
        assert result.pattern.name == "连接超时"
        assert result.confidence > 0.5

    def test_match_connection_refused(self):
        """测试连接被拒绝匹配"""
        engine = RulesEngine()
        result = engine.match("ECONNREFUSED: Connection refused by remote host")
        assert result is not None
        assert result.pattern.name == "连接被拒绝"
        assert result.confidence > 0.5

    def test_match_auth_failure(self):
        """测试认证失败匹配"""
        engine = RulesEngine()
        result = engine.match("Authentication failed: unauthorized access")
        assert result is not None
        assert result.pattern.name == "认证失败"
        assert result.confidence > 0.5

    def test_match_missing_field(self):
        """测试字段缺失匹配"""
        engine = RulesEngine()
        result = engine.match("Missing required field: patient_id is null")
        assert result is not None
        assert result.pattern.name == "字段缺失"
        assert result.confidence > 0.5

    def test_match_format_error(self):
        """测试格式错误匹配"""
        engine = RulesEngine()
        result = engine.match("Invalid format: malformed JSON at position 10")
        assert result is not None
        assert result.pattern.name == "格式错误"
        assert result.confidence > 0.5

    def test_match_database_error(self):
        """测试数据库错误匹配"""
        engine = RulesEngine()
        result = engine.match("Database error: ORA-01578 Oracle data corruption")
        assert result is not None
        assert result.pattern.name == "数据库错误"
        assert result.confidence > 0.5

    def test_match_hl7_error(self):
        """测试HL7消息错误匹配"""
        engine = RulesEngine()
        result = engine.match("HL7 message error: MSH segment malformed")
        assert result is not None
        assert result.pattern.name == "HL7消息错误"
        assert result.confidence > 0.5

    def test_match_xml_error(self):
        """测试XML解析错误匹配"""
        engine = RulesEngine()
        result = engine.match("XML parse error: SAXParseException at line 5")
        assert result is not None
        assert result.pattern.name == "XML解析错误"
        assert result.confidence > 0.5

    def test_match_network_unreachable(self):
        """测试网络不可达匹配"""
        engine = RulesEngine()
        result = engine.match("Network unreachable: no route to host 192.168.1.100")
        assert result is not None
        assert result.pattern.name == "网络不可达"
        assert result.confidence > 0.5

    def test_match_service_not_found(self):
        """测试服务未找到匹配"""
        engine = RulesEngine()
        result = engine.match("Service not found: 404 endpoint /api/v2/users")
        assert result is not None
        assert result.pattern.name == "服务未找到"
        assert result.confidence > 0.5

    def test_match_no_match(self):
        """测试无匹配情况"""
        engine = RulesEngine()
        result = engine.match("Everything is working fine today")
        # 可能匹配到某个低置信度的模式，或者完全不匹配
        # 取决于实现逻辑
        assert result is None or result.confidence < 0.3

    def test_match_batch(self):
        """测试批量匹配"""
        engine = RulesEngine()
        texts = [
            "Connection timeout",
            "Database error ORA-00942",
            "All systems operational"
        ]
        results = engine.match_batch(texts)
        assert len(results) == 3
        assert results[0] is not None  # timeout
        assert results[1] is not None  # database error
        # 第三个可能为 None 或低置信度

    def test_confidence_scoring(self):
        """测试置信度评分"""
        engine = RulesEngine()

        # 同时匹配正则和关键字应该有较高置信度
        high_conf_text = "timeout occurred after 30 seconds - connection timeout"
        high_result = engine.match(high_conf_text)

        # 只匹配部分关键字应该有较低置信度
        low_conf_text = "operation completed"
        low_result = engine.match(low_conf_text)

        # 高置信度应该大于低置信度
        if high_result and low_result:
            assert high_result.confidence > low_result.confidence
        elif high_result:
            # 如果 low_result 为 None，说明 low_conf_text 没有匹配任何模式
            assert high_result.confidence >= 0.5

    def test_chinese_keywords(self):
        """测试中文关键字匹配"""
        engine = RulesEngine()

        result = engine.match("系统报告：连接超时，请检查网络")
        assert result is not None
        assert result.pattern.error_type == "timeout"

        result = engine.match("错误：数据库错误，ORA-12154")
        assert result is not None
        assert result.pattern.error_type == "database_error"

    def test_mixed_case_keywords(self):
        """测试大小写不敏感匹配"""
        engine = RulesEngine()

        result = engine.match("TIMEOUT Error - Connection Timed Out")
        assert result is not None
        assert result.pattern.error_type == "timeout"

        result = engine.match("AUTHENTICATION FAILURE - Unauthorized")
        assert result is not None
        assert result.pattern.error_type == "auth_failure"

    def test_error_type_and_responsibility(self):
        """测试错误类型和责任方正确返回"""
        engine = RulesEngine()

        result = engine.match("Connection refused by target system")
        assert result is not None
        assert result.pattern.error_type == "connection_refused"
        assert result.pattern.responsibility == "目标服务/防火墙"

        result = engine.match("Authentication token expired")
        assert result is not None
        assert result.pattern.error_type == "auth_failure"
        assert result.pattern.responsibility == "身份认证系统"

    def test_triage_order(self):
        """测试排查顺序"""
        engine = RulesEngine()

        # 网络相关错误应该有较低的排查顺序（优先级高）
        network_result = engine.match("network unreachable")
        # 认证相关错误应该有较高的排查顺序（优先级低）
        auth_result = engine.match("authentication failed")

        if network_result and auth_result:
            assert network_result.pattern.triage_order <= auth_result.pattern.triage_order

    def test_matched_text_extraction(self):
        """测试匹配文本提取"""
        engine = RulesEngine()

        result = engine.match("Error: Connection timeout after 30 seconds")
        assert result is not None
        assert len(result.matched_text) > 0
        assert "timeout" in result.matched_text.lower()

    def test_multiple_patterns_same_text(self):
        """测试同一文本可能匹配多个模式的情况"""
        engine = RulesEngine()

        # 同时包含 timeout 和 connection 的文本
        result = engine.match("Connection timeout - network issue")

        # 应该匹配到其中一个，置信度高的那个
        assert result is not None
        assert result.pattern.name in ["连接超时", "连接被拒绝", "网络不可达"]

    def test_empty_text(self):
        """测试空文本"""
        engine = RulesEngine()
        result = engine.match("")
        assert result is None

    def test_special_characters(self):
        """测试特殊字符"""
        engine = RulesEngine()

        # 这个文本可能匹配多种模式（ERROR关键词），但应该匹配到某个错误模式
        result = engine.match("ERROR: Database@123!#$%^&*()")
        assert result is not None
        # 只要匹配到了任何预置错误模式即可
        assert result.pattern.error_type in [
            "database_error", "hl7_error", "format_error", "auth_failure"
        ]

    def test_unicode_text(self):
        """测试Unicode文本"""
        engine = RulesEngine()

        result = engine.match("错误: 连接超时 ❌ 请检查网络设置")
        assert result is not None
        assert result.pattern.error_type == "timeout"

    def test_his_specific_error_messages(self):
        """测试HIS特定错误消息"""
        engine = RulesEngine()

        # HL7 错误
        result = engine.match("HL7-999: MSH segment parsing failed - required field missing")
        assert result is not None
        assert result.pattern.error_type in ["hl7_error", "missing_field", "format_error"]

        # XML 错误
        result = engine.match("SOAP Fault: XML parsing error at line 100, column 50")
        assert result is not None
        assert result.pattern.error_type in ["xml_error", "format_error"]

    def test_default_patterns_count(self):
        """测试默认模式数量"""
        engine = RulesEngine()
        assert len(engine.DEFAULT_PATTERNS) >= 10  # 至少10种预置错误模式

    def test_pattern_order_preserved(self):
        """测试模式顺序保持"""
        custom_patterns = [
            ErrorPattern(
                name=f"Pattern{i}",
                regex=f"pattern{i}",
                keywords=[f"pattern{i}"],
                error_type=f"type{i}",
                responsibility="Test",
                triage_order=i
            )
            for i in range(5)
        ]
        engine = RulesEngine(patterns=custom_patterns)
        for i, pattern in enumerate(engine.patterns):
            assert pattern.name == f"Pattern{i}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])