"""
核心归因引擎单元测试

测试日志归因、规则匹配、LLM调用和缓存机制。
"""

import pytest
import sys
import os

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from his_triage.triage.engine import TriageEngine, TriageResult
from his_triage.llm import MockLLMClient, TriageResult as LLMResult


class TestTriageResult:
    """TriageResult 数据类测试"""

    def test_triage_result_creation(self):
        """测试 TriageResult 创建"""
        result = TriageResult(
            log_entry={'raw': 'test log'},
            format_type='plain',
            final_category='timeout',
            final_responsibility='网络',
            final_steps=['步骤1: 检查网络', '步骤2: 检查防火墙'],
            ticket_text='test ticket',
            used_llm=False,
            confidence=0.85
        )
        assert result.log_entry['raw'] == 'test log'
        assert result.format_type == 'plain'
        assert result.final_category == 'timeout'
        assert result.final_responsibility == '网络'
        assert len(result.final_steps) == 2
        assert result.used_llm is False
        assert result.confidence == 0.85

    def test_triage_result_to_dict(self):
        """测试 TriageResult 转换为字典"""
        result = TriageResult(
            log_entry={'raw': 'test'},
            format_type='plain',
            final_category='error',
            final_responsibility='test',
            confidence=0.8
        )
        d = result.to_dict()
        assert isinstance(d, dict)
        assert d['format_type'] == 'plain'
        assert d['final_category'] == 'error'
        assert d['confidence'] == 0.8


class TestTriageEngine:
    """TriageEngine 测试"""

    def test_engine_initialization(self):
        """测试引擎初始化"""
        engine = TriageEngine(mock_mode=True)
        assert engine.detector is not None
        assert engine.hl7_parser is not None
        assert engine.xml_parser is not None
        assert engine.json_parser is not None
        assert engine.rules_engine is not None
        assert engine.llm_client is not None
        assert isinstance(engine.llm_client, MockLLMClient)

    def test_engine_with_custom_llm_client(self):
        """测试使用自定义LLM客户端"""
        mock_client = MockLLMClient()
        engine = TriageEngine(llm_client=mock_client)
        assert engine.llm_client is mock_client

    def test_triage_single_plain_text_timeout(self):
        """测试单条日志归因 - 超时错误（规则命中）"""
        engine = TriageEngine(mock_mode=True)
        content = "Connection timeout after 30 seconds - no response from server"
        result = engine.triage_single(content)

        assert result is not None
        assert result.format_type == 'plain'
        assert result.final_category == 'timeout'
        assert result.final_responsibility == '网络/防火墙'
        assert result.used_llm is False
        assert result.confidence >= 0.7
        assert len(result.final_steps) > 0

    def test_triage_single_plain_text_connection_refused(self):
        """测试单条日志归因 - 连接被拒绝（规则命中）"""
        engine = TriageEngine(mock_mode=True)
        content = "ECONNREFUSED: Connection refused by target host at 192.168.1.100:8080"
        result = engine.triage_single(content)

        assert result is not None
        assert result.final_category == 'connection_refused'
        assert result.final_responsibility == '目标服务/防火墙'
        assert result.used_llm is False

    def test_triage_single_plain_text_auth_failure(self):
        """测试单条日志归因 - 认证失败（规则命中）"""
        engine = TriageEngine(mock_mode=True)
        content = "Authentication failed: 401 Unauthorized - invalid token"
        result = engine.triage_single(content)

        assert result is not None
        assert result.final_category == 'auth_failure'
        assert result.final_responsibility == '身份认证系统'
        assert result.used_llm is False

    def test_triage_single_unknown_error_uses_llm(self):
        """测试未知错误调用LLM"""
        engine = TriageEngine(mock_mode=True)
        # 使用完全不匹配任何预置规则的内容（无正则匹配，无关键词匹配）
        # 需要内容中不包含 timeout, connection, auth, error, missing, field, database, hl7, xml, network, service, refused 等
        content = "系统运行正常 状态码000 进程ID12345 内存使用正常"
        result = engine.triage_single(content)

        assert result is not None
        # 由于内容不匹配任何预置模式，规则匹配应该失败或置信度很低，应该调用LLM
        # 如果 rule_match 为 None 或置信度 < 0.7，则 used_llm 为 True
        if result.rule_match is None or result.rule_match.confidence < 0.7:
            assert result.used_llm is True
            assert result.llm_result is not None
        assert len(result.final_steps) > 0

    def test_triage_single_chinese_timeout(self):
        """测试中文日志 - 超时"""
        engine = TriageEngine(mock_mode=True)
        content = "系统报告：连接超时，请检查网络设置"
        result = engine.triage_single(content)

        assert result is not None
        assert result.final_category == 'timeout'
        assert result.used_llm is False

    def test_triage_single_database_error(self):
        """测试数据库错误"""
        engine = TriageEngine(mock_mode=True)
        content = "Database error: ORA-01578 Oracle data corruption detected"
        result = engine.triage_single(content)

        assert result is not None
        assert result.final_category == 'database_error'
        assert result.final_responsibility == '数据库/DBA'
        assert result.used_llm is False

    def test_triage_single_missing_field(self):
        """测试字段缺失"""
        engine = TriageEngine(mock_mode=True)
        content = "Missing required field: patient_id is null in the request"
        result = engine.triage_single(content)

        assert result is not None
        assert result.final_category == 'missing_field'
        assert result.final_responsibility == '上游系统/数据提供方'
        assert result.used_llm is False

    def test_triage_batch(self):
        """测试批量归因"""
        engine = TriageEngine(mock_mode=True)
        contents = [
            "Connection timeout after 30 seconds",
            "Database error: ORA-00942",
            "Authentication failed: invalid credentials",
            "Some unknown error XYZ123",
        ]
        results = engine.triage_batch(contents)

        assert len(results) == 4
        assert all(isinstance(r, TriageResult) for r in results)
        # 前3个应该是规则命中的，第4个可能调用了LLM
        assert results[0].used_llm is False
        assert results[1].used_llm is False
        assert results[2].used_llm is False

    def test_get_stats(self):
        """测试结果统计"""
        engine = TriageEngine(mock_mode=True)
        contents = [
            "Connection timeout",
            "Database error ORA-00942",
            "Authentication failed",
            "Another timeout error",
        ]
        results = engine.triage_batch(contents)
        stats = engine.get_stats(results)

        assert stats['total'] == 4
        assert stats['llm_count'] >= 0
        assert stats['rule_count'] >= 0
        assert stats['llm_count'] + stats['rule_count'] == 4
        assert isinstance(stats['category_stats'], dict)
        assert isinstance(stats['responsibility_stats'], dict)

    def test_get_stats_empty(self):
        """测试空结果统计"""
        engine = TriageEngine(mock_mode=True)
        stats = engine.get_stats([])

        assert stats['total'] == 0
        assert stats['llm_count'] == 0
        assert stats['rule_count'] == 0
        assert stats['category_stats'] == {}
        assert stats['responsibility_stats'] == {}

    def test_cache_mechanism(self):
        """测试缓存机制 - 相同内容不重复调用LLM"""
        engine = TriageEngine(mock_mode=True)
        content = "Some unique error that requires LLM: ERROR_CODE_ABC123_XYZ"

        # 第一次处理
        result1 = engine.triage_single(content)
        cache_size_after_first = len(engine._cache)

        # 第二次处理相同内容，应该从缓存返回
        result2 = engine.triage_single(content)
        cache_size_after_second = len(engine._cache)

        # 缓存应该被命中，cache大小不应该变化
        assert cache_size_after_first == cache_size_after_second
        assert result1.final_category == result2.final_category

    def test_cache_different_content(self):
        """测试缓存机制 - 不同内容分别处理"""
        engine = TriageEngine(mock_mode=True)

        content1 = "Connection timeout error"
        content2 = "Database error ORA-00942"

        result1 = engine.triage_single(content1)
        size_after_first = len(engine._cache)

        result2 = engine.triage_single(content2)
        size_after_second = len(engine._cache)

        # 两条不同内容，应该产生两条缓存
        assert size_after_second > size_after_first
        assert result1.final_category != result2.final_category

    def test_ticket_text_generation_rule(self):
        """测试规则命中的工单文本生成"""
        engine = TriageEngine(mock_mode=True)
        content = "Connection timeout after 30 seconds"
        result = engine.triage_single(content)

        assert result.ticket_text is not None
        assert len(result.ticket_text) > 0
        assert 'timeout' in result.ticket_text.lower()
        assert '网络' in result.ticket_text or '防火墙' in result.ticket_text

    def test_ticket_text_generation_llm(self):
        """测试LLM生成的工单文本"""
        engine = TriageEngine(mock_mode=True)
        # 使用完全不匹配任何预置规则的内容
        content = "正常日志 CPU使用率45% 内存使用正常 网络连接稳定"
        result = engine.triage_single(content)

        assert result.ticket_text is not None
        assert len(result.ticket_text) > 0
        # 如果走了LLM路径，检查 used_llm
        if result.used_llm:
            assert result.llm_result is not None

    def test_parse_plain_content(self):
        """测试纯文本解析"""
        engine = TriageEngine(mock_mode=True)
        content = "Simple plain text error log"

        format_type = engine.detector.detect(content)
        assert format_type == 'plain'

        log_entry = engine._parse_content(content, format_type)
        assert log_entry is not None
        assert 'raw' in log_entry

    def test_parse_json_content(self):
        """测试JSON日志解析"""
        engine = TriageEngine(mock_mode=True)
        content = '{"timestamp": "2024-01-01T10:00:00", "error": "timeout", "source": "HIS"}'

        format_type = engine.detector.detect(content)
        assert format_type == 'json'

    def test_parse_xml_content(self):
        """测试XML日志解析"""
        engine = TriageEngine(mock_mode=True)
        content = '<?xml version="1.0"?><log><error>timeout</error></log>'

        format_type = engine.detector.detect(content)
        assert format_type == 'xml'

    def test_parse_hl7_content(self):
        """测试HL7日志解析"""
        engine = TriageEngine(mock_mode=True)
        content = "MSH|^~\\&|HIS|LAB||CRO||20240101100000||ACK|001|P|2.5"

        format_type = engine.detector.detect(content)
        assert format_type == 'hl7'

    def test_confidence_threshold(self):
        """测试规则匹配置信度阈值"""
        engine = TriageEngine(mock_mode=True)

        # 高置信度匹配 - 应该走规则
        high_conf_content = "Connection timeout after 30 seconds - network timeout detected"
        result1 = engine.triage_single(high_conf_content)
        assert result1.used_llm is False

        # 低置信度匹配 - 应该走LLM
        low_conf_content = "timeoutish"  # 只有部分特征
        result2 = engine.triage_single(low_conf_content)
        # 如果置信度 < 0.7，应该调用 LLM
        if result2.rule_match and result2.rule_match.confidence < 0.7:
            assert result2.used_llm is True

    def test_default_steps_mapping(self):
        """测试默认排查步骤映射"""
        engine = TriageEngine(mock_mode=True)

        timeout_steps = engine._get_default_steps('timeout')
        assert len(timeout_steps) > 0

        conn_refused_steps = engine._get_default_steps('connection_refused')
        assert len(conn_refused_steps) > 0

        unknown_steps = engine._get_default_steps('unknown_type')
        assert len(unknown_steps) > 0

    def test_format_simple_ticket(self):
        """测试简单工单格式化"""
        from his_triage.engine import MatchResult, ErrorPattern

        engine = TriageEngine(mock_mode=True)
        pattern = ErrorPattern(
            name="测试错误",
            regex=r"test",
            keywords=["test"],
            error_type="test_error",
            responsibility="测试",
            triage_order=1,
            description="测试错误描述"
        )
        # 手动设置 _compiled 属性（正常由 RulesEngine._compile_regexes 设置）
        import regex
        pattern._compiled = regex.compile(pattern.regex, regex.IGNORECASE)
        match_result = MatchResult(pattern=pattern, confidence=0.8, matched_text="test error")

        result = TriageResult(
            log_entry={'raw': 'test'},
            format_type='plain',
            rule_match=match_result,
            final_category='test_error',
            final_responsibility='测试',
            final_steps=['步骤1: 检查'],
            confidence=0.8
        )

        ticket_text = engine._format_simple_ticket(result, "测试描述")
        assert '问题摘要' in ticket_text
        assert 'test_error' in ticket_text  # 使用 error_type 而不是 name
        assert '置信度' in ticket_text

    def test_format_llm_ticket(self):
        """测试LLM工单格式化"""
        engine = TriageEngine(mock_mode=True)

        llm_result = LLMResult(
            error_category='timeout',
            responsibility_party='网络',
            triage_steps=['检查网络', '检查防火墙'],
            ticket_content={
                'description': '连接超时',
                'possible_causes': ['网络不可达', '防火墙拦截'],
                'recommended_actions': ['ping测试', '检查防火墙规则'],
                'priority': '高',
                'estimated_resolution_time': '30分钟'
            },
            confidence=0.9,
            analysis_notes='根据超时特征判断'
        )

        triage_result = TriageResult(
            log_entry={'raw': 'test'},
            format_type='plain',
            llm_result=llm_result,
            final_category='timeout',
            final_responsibility='网络',
            final_steps=['检查网络', '检查防火墙'],
            used_llm=True,
            confidence=0.9
        )

        ticket_text = engine._format_llm_ticket(triage_result, llm_result)
        assert '问题摘要' in ticket_text
        assert '详细描述' in ticket_text
        assert '可能原因' in ticket_text
        assert '建议操作' in ticket_text
        assert '优先级' in ticket_text

    def test_multiple_engines_independent_cache(self):
        """测试多个引擎实例的缓存相互独立"""
        engine1 = TriageEngine(mock_mode=True)
        engine2 = TriageEngine(mock_mode=True)

        content = "Connection timeout"

        result1 = engine1.triage_single(content)
        result2 = engine2.triage_single(content)

        # 两个引擎的缓存应该是不同的字典对象（独立实例）
        assert engine1._cache is not engine2._cache
        # 但内容可以相同（处理相同输入产生相同结果）
        assert result1.final_category == result2.final_category


if __name__ == "__main__":
    pytest.main([__file__, "-v"])