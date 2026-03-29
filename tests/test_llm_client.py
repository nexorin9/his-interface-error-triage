"""
LLM客户端模块单元测试

测试LLMClient抽象基类、MockLLMClient、AnthropicLLMClient和工厂方法。
"""

import pytest
import sys
import os
import json

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from his_triage.llm.llm_client import (
    LLMClient,
    MockLLMClient,
    AnthropicLLMClient,
    TriageResult,
    from_env,
)


class TestTriageResult:
    """TriageResult数据类测试"""

    def test_triage_result_default_values(self):
        """测试默认值为空"""
        result = TriageResult()
        assert result.error_category == ""
        assert result.responsibility_party == ""
        assert result.triage_steps == []
        assert result.ticket_content == {}
        assert result.confidence == 0.0
        assert result.analysis_notes == ""
        assert result.raw_response == ""

    def test_triage_result_with_values(self):
        """测试带值的TriageResult"""
        result = TriageResult(
            error_category="timeout",
            responsibility_party="网络",
            triage_steps=["检查网络", "检查防火墙"],
            ticket_content={"summary": "超时"},
            confidence=0.9,
            analysis_notes="测试备注",
            raw_response="raw text"
        )
        assert result.error_category == "timeout"
        assert result.responsibility_party == "网络"
        assert len(result.triage_steps) == 2
        assert result.ticket_content["summary"] == "超时"
        assert result.confidence == 0.9
        assert result.analysis_notes == "测试备注"
        assert result.raw_response == "raw text"

    def test_triage_result_to_dict(self):
        """测试转换为字典"""
        result = TriageResult(
            error_category="missing_field",
            responsibility_party="上游系统",
            triage_steps=["检查字段"],
            ticket_content={"summary": "字段缺失"},
            confidence=0.85,
            analysis_notes="分析说明"
        )
        d = result.to_dict()
        assert isinstance(d, dict)
        assert d["error_category"] == "missing_field"
        assert d["responsibility_party"] == "上游系统"
        assert d["triage_steps"] == ["检查字段"]
        assert d["ticket_content"]["summary"] == "字段缺失"
        assert d["confidence"] == 0.85
        assert d["analysis_notes"] == "分析说明"

    def test_triage_result_to_dict_excludes_raw(self):
        """测试to_dict不包含raw_response"""
        result = TriageResult(raw_response="some raw response")
        d = result.to_dict()
        assert "raw_response" not in d


class TestMockLLMClient:
    """Mock LLM客户端测试"""

    def test_mock_client_exists(self):
        """测试Mock客户端可实例化"""
        client = MockLLMClient()
        assert client is not None

    def test_mock_client_has_preset_results(self):
        """测试Mock客户端有预设结果"""
        client = MockLLMClient()
        assert hasattr(client, '_mock_results')
        assert len(client._mock_results) >= 2

    def test_mock_client_call_triage_returns_result(self):
        """测试call_triage返回TriageResult"""
        client = MockLLMClient()
        result = client.call_triage("system prompt", "user prompt")
        assert isinstance(result, TriageResult)
        assert result.error_category in ["timeout", "missing_field"]

    def test_mock_client_call_triage_sets_raw_response(self):
        """测试call_triage设置raw_response"""
        client = MockLLMClient()
        result = client.call_triage("system prompt", "user prompt")
        assert result.raw_response != ""
        assert "[Mock]" in result.raw_response

    def test_mock_client_call_triage_has_valid_result_fields(self):
        """测试返回结果包含所有必要字段"""
        client = MockLLMClient()
        result = client.call_triage("system", "user")
        assert result.error_category != ""
        assert result.responsibility_party != ""
        assert len(result.triage_steps) > 0
        assert isinstance(result.ticket_content, dict)
        assert "summary" in result.ticket_content
        assert "priority" in result.ticket_content
        assert 0.0 <= result.confidence <= 1.0

    def test_mock_client_multiple_calls(self):
        """测试多次调用返回不同结果（随机选择）"""
        client = MockLLMClient()
        results = [client.call_triage("s", "u") for _ in range(10)]
        categories = [r.error_category for r in results]
        # 两种预设结果至少有一种出现
        assert "timeout" in categories or "missing_field" in categories


class TestAnthropicLLMClient:
    """Anthropic API客户端测试"""

    def test_anthropic_client_init_default(self):
        """测试默认初始化"""
        client = AnthropicLLMClient()
        assert client is not None
        assert client.model == "claude-3-5-haiku-20241022"

    def test_anthropic_client_init_with_api_key(self):
        """测试带API密钥初始化"""
        client = AnthropicLLMClient(api_key="test-key-123")
        assert client.api_key == "test-key-123"

    def test_anthropic_client_init_with_model(self):
        """测试自定义模型"""
        client = AnthropicLLMClient(model="claude-3-5-sonnet-20241022")
        assert client.model == "claude-3-5-sonnet-20241022"

    def test_anthropic_client_has_get_client_method(self):
        """测试有获取客户端方法"""
        client = AnthropicLLMClient(api_key="test-key")
        assert hasattr(client, '_get_client')

    def test_anthropic_client_has_parse_response_method(self):
        """测试有响应解析方法"""
        client = AnthropicLLMClient()
        assert hasattr(client, 'parse_triage_response')

    def test_parse_triage_response_with_valid_json(self):
        """测试解析有效JSON响应"""
        client = AnthropicLLMClient()
        raw_response = '''```json
{
  "error_category": "timeout",
  "responsibility_party": "网络",
  "triage_steps": ["ping", "check firewall"],
  "ticket_content": {
    "summary": "连接超时",
    "description": "测试描述",
    "possible_causes": ["原因1"],
    "recommended_actions": ["操作1"],
    "priority": "高",
    "estimated_resolution_time": "30分钟"
  },
  "confidence": 0.92,
  "analysis_notes": "分析备注"
}
```'''
        result = client.parse_triage_response(raw_response)
        assert result.error_category == "timeout"
        assert result.responsibility_party == "网络"
        assert result.triage_steps == ["ping", "check firewall"]
        assert result.ticket_content["summary"] == "连接超时"
        assert result.confidence == 0.92
        assert result.analysis_notes == "分析备注"

    def test_parse_triage_response_with_plain_json(self):
        """测试解析纯JSON响应（无代码块）"""
        client = AnthropicLLMClient()
        raw_response = '''{
  "error_category": "missing_field",
  "responsibility_party": "上游",
  "triage_steps": ["检查"],
  "ticket_content": {"summary": "缺失"},
  "confidence": 0.88,
  "analysis_notes": ""
}'''
        result = client.parse_triage_response(raw_response)
        assert result.error_category == "missing_field"
        assert result.responsibility_party == "上游"

    def test_parse_triage_response_with_invalid_json(self):
        """测试解析无效JSON时的降级处理"""
        client = AnthropicLLMClient()
        raw_response = "这是一段纯文本响应，不包含有效的JSON"
        result = client.parse_triage_response(raw_response)
        # 无法解析JSON时，error_category应为空，结果仍有raw_response
        assert result.error_category == ""
        assert result.raw_response == raw_response

    def test_parse_triage_response_partial_json(self):
        """测试解析部分JSON（只有部分字段）"""
        client = AnthropicLLMClient()
        raw_response = '{"error_category": "timeout", "confidence": 0.8}'
        result = client.parse_triage_response(raw_response)
        assert result.error_category == "timeout"
        assert result.confidence == 0.8
        assert result.responsibility_party == ""  # 未提供

    def test_parse_triage_response_with_nested_content(self):
        """测试解析包含嵌套ticket_content的响应"""
        client = AnthropicLLMClient()
        raw_response = json.dumps({
            "error_category": "connection_refused",
            "responsibility_party": "目标服务",
            "triage_steps": ["检查服务状态", "检查端口", "检查日志"],
            "ticket_content": {
                "summary": "连接被拒绝",
                "description": "目标服务拒绝了连接请求",
                "possible_causes": ["服务未启动", "端口配置错误", "防火墙拦截"],
                "recommended_actions": ["确认服务运行", "检查端口配置", "检查防火墙规则"],
                "priority": "高",
                "estimated_resolution_time": "1小时"
            },
            "confidence": 0.95,
            "analysis_notes": "连接拒绝错误"
        })
        result = client.parse_triage_response(raw_response)
        assert result.error_category == "connection_refused"
        assert result.responsibility_party == "目标服务"
        assert len(result.triage_steps) == 3
        assert result.ticket_content["priority"] == "高"
        assert result.ticket_content["estimated_resolution_time"] == "1小时"
        assert result.confidence == 0.95


class TestFromEnvFactory:
    """工厂方法测试"""

    def test_from_env_without_api_key_returns_mock(self):
        """测试无API_KEY环境变量时返回Mock客户端"""
        # 确保没有ANTHROPIC_API_KEY环境变量
        original = os.environ.get("ANTHROPIC_API_KEY", "")
        if original:
            os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            client = from_env()
            assert isinstance(client, MockLLMClient)
        finally:
            if original:
                os.environ["ANTHROPIC_API_KEY"] = original

    def test_from_env_with_api_key_returns_anthropic(self):
        """测试有API_KEY环境变量时返回Anthropic客户端"""
        os.environ["ANTHROPIC_API_KEY"] = "sk-test-key-12345"
        try:
            client = from_env()
            assert isinstance(client, AnthropicLLMClient)
        finally:
            os.environ.pop("ANTHROPIC_API_KEY", None)


class TestLLMClientAbstract:
    """抽象基类测试"""

    def test_llm_client_is_abc(self):
        """测试LLMClient是抽象基类"""
        assert hasattr(LLMClient, 'call_triage')

    def test_llm_client_call_triage_is_abstract(self):
        """测试call_triage是抽象方法"""
        # 直接实例化应该失败（抽象类）
        with pytest.raises(TypeError):
            LLMClient()


class TestMockClientData:
    """Mock客户端预设数据测试"""

    def test_mock_has_timeout_result(self):
        """测试Mock有超时类型结果"""
        client = MockLLMClient()
        timeout_results = [r for r in client._mock_results if r.error_category == "timeout"]
        assert len(timeout_results) >= 1
        result = timeout_results[0]
        assert result.responsibility_party == "网络/防火墙"
        assert len(result.triage_steps) >= 3
        assert result.ticket_content["priority"] == "高"

    def test_mock_has_missing_field_result(self):
        """测试Mock有字段缺失类型结果"""
        client = MockLLMClient()
        missing_results = [r for r in client._mock_results if r.error_category == "missing_field"]
        assert len(missing_results) >= 1
        result = missing_results[0]
        assert result.responsibility_party == "上游系统/数据提供方"
        assert result.ticket_content["priority"] == "中"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])