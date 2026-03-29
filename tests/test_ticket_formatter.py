"""
工单格式化模块单元测试
"""

import json
import pytest
from unittest.mock import MagicMock

from his_triage.formatters.ticket_formatter import (
    TicketFormatter,
    format_plain,
    format_markdown,
    format_json,
)
from his_triage.triage.engine import TriageResult


def create_mock_triage_result(
    category: str = "timeout",
    responsibility: str = "网络/防火墙",
    confidence: float = 0.92,
    used_llm: bool = True,
) -> TriageResult:
    """创建测试用的 TriageResult 对象"""
    result = TriageResult(
        log_entry={
            "source_system": "HIS",
            "target_system": "PACS",
            "error_code": "E001",
            "error_message": "Connection timeout",
            "timestamp": "2024-03-15T10:30:00",
            "raw": "some raw log content",
        },
        format_type="json",
        final_category=category,
        final_responsibility=responsibility,
        final_steps=[
            "检查网络连通性（ping）",
            "检查防火墙规则",
            "检查目标服务端口",
            "查看是否有安全设备拦截",
        ],
        ticket_text="接口连接超时，请检查网络状态。",
        used_llm=used_llm,
        confidence=confidence,
    )

    # 添加 mock llm_result
    if used_llm:
        from his_triage.llm import TriageResult as LLMResult
        result.llm_result = LLMResult(
            error_category=category,
            responsibility_party=responsibility,
            triage_steps=result.final_steps,
            ticket_content={
                "summary": "接口连接超时",
                "description": "调用目标系统接口时发生连接超时",
                "possible_causes": ["网络不可达", "防火墙拦截", "目标服务无响应"],
                "recommended_actions": ["检查网络连通性", "检查防火墙日志"],
                "priority": "高",
                "estimated_resolution_time": "30分钟",
            },
            confidence=confidence,
            analysis_notes="根据超时特征判断",
        )

    # 添加 mock rule_match
    result.rule_match = MagicMock()
    result.rule_match.pattern.name = "timeout_pattern"
    result.rule_match.pattern.error_type = category
    result.rule_match.pattern.responsibility = responsibility
    result.rule_match.pattern.description = "连接超时错误"
    result.rule_match.confidence = confidence

    return result


class TestTicketFormatterPlain:
    """纯文本格式测试"""

    def test_format_plain_basic(self):
        """测试基本纯文本格式"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_plain(result)

        assert "HIS接口错误归因工单" in output
        assert "【错误类型】timeout" in output
        assert "【可能责任方】网络/防火墙" in output
        assert "【置信度】92%" in output
        assert "【日志格式】json" in output

    def test_format_plain_steps(self):
        """测试排查步骤格式化"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_plain(result)

        assert "【建议排查步骤】" in output
        assert "1. 检查网络连通性（ping）" in output
        assert "2. 检查防火墙规则" in output

    def test_format_plain_with_historical_issues(self):
        """测试包含历史类似问题"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_plain(result)

        # timeout 类型应该匹配到历史问题
        assert "【历史类似问题】" in output
        assert "HIS-2024-" in output

    def test_format_plain_no_historical_match(self):
        """测试无匹配历史问题时仍显示一条"""
        result = create_mock_triage_result(category="unknown_error")
        formatter = TicketFormatter()

        output = formatter.format_plain(result)

        # 应该仍显示历史问题（作为mock数据）
        assert "【历史类似问题】" in output


class TestTicketFormatterMarkdown:
    """Markdown格式测试"""

    def test_format_markdown_basic(self):
        """测试基本Markdown格式"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_markdown(result)

        assert "# HIS接口错误归因工单" in output
        assert "| 错误类型 | timeout |" in output
        assert "| 可能责任方 | 网络/防火墙 |" in output
        assert "| 置信度 | 92% |" in output

    def test_format_markdown_steps(self):
        """测试排查步骤"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_markdown(result)

        assert "## 建议排查步骤" in output
        assert "1. 检查网络连通性（ping）" in output

    def test_format_markdown_with_historical(self):
        """测试包含历史问题"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_markdown(result)

        assert "## 历史类似问题" in output

    def test_format_markdown_llm_flag(self):
        """测试LLM使用标志"""
        result_used_llm = create_mock_triage_result(used_llm=True)
        result_no_llm = create_mock_triage_result(used_llm=False)

        formatter = TicketFormatter()

        output_used = formatter.format_markdown(result_used_llm)
        output_no_used = formatter.format_markdown(result_no_llm)

        assert "使用LLM分析 | 是 |" in output_used
        assert "使用LLM分析 | 否 |" in output_no_used


class TestTicketFormatterJson:
    """JSON格式测试"""

    def test_format_json_basic(self):
        """测试基本JSON格式"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_json(result)

        data = json.loads(output)

        assert data["error_category"] == "timeout"
        assert data["responsibility_party"] == "网络/防火墙"
        assert data["confidence"] == 0.92
        assert data["format_type"] == "json"
        assert data["used_llm"] is True

    def test_format_json_steps(self):
        """测试排查步骤"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_json(result)
        data = json.loads(output)

        assert len(data["triage_steps"]) == 4
        assert "检查网络连通性（ping）" in data["triage_steps"]

    def test_format_json_with_rule_match(self):
        """测试包含规则匹配信息"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_json(result)
        data = json.loads(output)

        assert "rule_match" in data
        assert data["rule_match"]["pattern_name"] == "timeout_pattern"
        assert data["rule_match"]["confidence"] == 0.92

    def test_format_json_with_llm_result(self):
        """测试包含LLM分析结果"""
        result = create_mock_triage_result(used_llm=True)
        formatter = TicketFormatter()

        output = formatter.format_json(result)
        data = json.loads(output)

        assert "llm_analysis" in data
        assert data["llm_analysis"]["error_category"] == "timeout"

    def test_format_json_with_historical_issues(self):
        """测试包含历史问题"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_json(result)
        data = json.loads(output)

        assert "historical_issues" in data
        assert len(data["historical_issues"]) >= 1

    def test_format_json_valid(self):
        """测试输出是合法JSON"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format_json(result)

        # 不应抛出异常
        data = json.loads(output)
        assert isinstance(data, dict)


class TestTicketFormatterClass:
    """TicketFormatter类测试"""

    def test_format_method_plain(self):
        """测试format方法调用plain"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format(result, "plain")

        assert "【错误类型】timeout" in output

    def test_format_method_markdown(self):
        """测试format方法调用markdown"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format(result, "markdown")

        assert "# HIS接口错误归因工单" in output

    def test_format_method_json(self):
        """测试format方法调用json"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format(result, "json")

        data = json.loads(output)
        assert data["error_category"] == "timeout"

    def test_format_method_default(self):
        """测试format方法默认格式"""
        result = create_mock_triage_result()
        formatter = TicketFormatter()

        output = formatter.format(result)

        assert "【错误类型】timeout" in output


class TestStandaloneFunctions:
    """独立函数向后兼容测试"""

    def test_format_plain_function(self):
        """测试独立format_plain函数"""
        result = create_mock_triage_result()
        output = format_plain(result)

        assert "【错误类型】timeout" in output

    def test_format_markdown_function(self):
        """测试独立format_markdown函数"""
        result = create_mock_triage_result()
        output = format_markdown(result)

        assert "# HIS接口错误归因工单" in output

    def test_format_json_function(self):
        """测试独立format_json函数"""
        result = create_mock_triage_result()
        output = format_json(result)

        data = json.loads(output)
        assert data["error_category"] == "timeout"


class TestHistoricalIssues:
    """历史问题匹配测试"""

    def test_timeout_match(self):
        """测试timeout类型匹配"""
        result = create_mock_triage_result(category="timeout")
        formatter = TicketFormatter()

        issues = formatter._get_historical_issues("timeout")

        assert len(issues) >= 1
        assert all("timeout" in issue["error_type"] for issue in issues)

    def test_missing_field_match(self):
        """测试missing_field类型匹配"""
        result = create_mock_triage_result(category="missing_field")
        formatter = TicketFormatter()

        issues = formatter._get_historical_issues("missing_field")

        assert len(issues) >= 1
        assert any("missing_field" in issue["error_type"] for issue in issues)

    def test_empty_category(self):
        """测试空错误类型"""
        formatter = TicketFormatter()

        issues = formatter._get_historical_issues("")

        assert issues == []

    def test_unknown_category_returns_mock(self):
        """测试未知类型返回mock数据"""
        formatter = TicketFormatter()

        issues = formatter._get_historical_issues("completely_unknown_error_type_xyz")

        # 应该返回mock数据
        assert len(issues) >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])