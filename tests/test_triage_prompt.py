"""
LLM归因提示词模块单元测试

测试提示词模板、输出Schema和渲染函数。
"""

import pytest
import sys
import os

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from his_triage.llm.triage_prompt import (
    triage_system_prompt,
    triage_user_prompt_template,
    triage_output_schema,
    render_triage_prompt,
)


class TestTriageSystemPrompt:
    """系统提示词测试"""

    def test_system_prompt_exists(self):
        """测试系统提示词存在"""
        assert triage_system_prompt is not None
        assert len(triage_system_prompt) > 0

    def test_system_prompt_contains_role(self):
        """测试系统提示词包含角色定义"""
        assert "HIS接口故障归因专家" in triage_system_prompt

    def test_system_prompt_contains_responsibilities(self):
        """测试系统提示词包含职责说明"""
        assert "业务语义" in triage_system_prompt
        assert "错误类型" in triage_system_prompt
        assert "责任方" in triage_system_prompt
        assert "排查顺序" in triage_system_prompt

    def test_system_prompt_contains_output_instruction(self):
        """测试系统提示词包含输出要求"""
        assert "ITSM" in triage_system_prompt or "工单" in triage_system_prompt

    def test_system_prompt_is_chinese(self):
        """测试系统提示词使用中文"""
        # 检查是否包含中文字符
        has_chinese = any('\u4e00' <= char <= '\u9fff' for char in triage_system_prompt)
        assert has_chinese, "系统提示词应使用中文"


class TestTriageUserPromptTemplate:
    """用户提示词模板测试"""

    def test_user_template_exists(self):
        """测试用户提示词模板存在"""
        assert triage_user_prompt_template is not None
        assert len(triage_user_prompt_template) > 0

    def test_user_template_contains_placeholders(self):
        """测试用户模板包含必要的占位符"""
        assert "{format_type}" in triage_user_prompt_template
        assert "{source_system}" in triage_user_prompt_template
        assert "{target_system}" in triage_user_prompt_template
        assert "{error_code}" in triage_user_prompt_template
        assert "{timestamp}" in triage_user_prompt_template
        assert "{log_content}" in triage_user_prompt_template

    def test_user_template_contains_analysis_requirements(self):
        """测试用户模板包含分析要求"""
        assert "错误类型" in triage_user_prompt_template
        assert "责任方" in triage_user_prompt_template
        assert "排查顺序" in triage_user_prompt_template
        assert "工单内容" in triage_user_prompt_template

    def test_user_template_contains_output_format(self):
        """测试用户模板包含输出格式说明"""
        assert "JSON" in triage_user_prompt_template
        assert "error_category" in triage_user_prompt_template
        assert "responsibility_party" in triage_user_prompt_template
        assert "triage_steps" in triage_user_prompt_template


class TestTriageOutputSchema:
    """输出Schema测试"""

    def test_output_schema_exists(self):
        """测试输出Schema存在"""
        assert triage_output_schema is not None
        assert isinstance(triage_output_schema, dict)

    def test_output_schema_has_required_fields(self):
        """测试Schema包含必要字段"""
        assert "error_category" in triage_output_schema
        assert "responsibility_party" in triage_output_schema
        assert "triage_steps" in triage_output_schema
        assert "ticket_content" in triage_output_schema
        assert "confidence" in triage_output_schema
        assert "analysis_notes" in triage_output_schema

    def test_output_schema_ticket_content_fields(self):
        """测试ticket_content包含必要字段"""
        ticket_content = triage_output_schema.get("ticket_content", {})
        assert isinstance(ticket_content, dict)
        assert "summary" in ticket_content
        assert "description" in ticket_content
        assert "possible_causes" in ticket_content
        assert "recommended_actions" in ticket_content
        assert "priority" in ticket_content
        assert "estimated_resolution_time" in ticket_content

    def test_output_schema_field_descriptions(self):
        """测试Schema字段描述为字符串"""
        for key, value in triage_output_schema.items():
            if key != "ticket_content":
                assert isinstance(value, str), f"{key} should be a string description"


class TestRenderTriagePrompt:
    """提示词渲染函数测试"""

    def test_render_returns_tuple(self):
        """测试渲染函数返回元组"""
        result = render_triage_prompt("test log content")
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_render_returns_system_and_user_prompts(self):
        """测试渲染返回系统提示词和用户提示词"""
        system_prompt, user_prompt = render_triage_prompt("test log")
        assert system_prompt == triage_system_prompt
        assert isinstance(user_prompt, str)

    def test_render_with_all_parameters(self):
        """测试带所有参数的渲染"""
        system_prompt, user_prompt = render_triage_prompt(
            log_content="Connection timeout error",
            format_type="HL7",
            source_system="门诊系统",
            target_system="检验系统",
            error_code=" timeout",
            timestamp="2026-03-30 10:30:00"
        )

        assert "HL7" in user_prompt
        assert "门诊系统" in user_prompt
        assert "检验系统" in user_prompt
        assert "timeout" in user_prompt
        assert "2026-03-30 10:30:00" in user_prompt
        assert "Connection timeout error" in user_prompt

    def test_render_with_default_parameters(self):
        """测试使用默认参数的渲染"""
        _, user_prompt = render_triage_prompt("simple error log")

        assert "未知" in user_prompt
        assert "simple error log" in user_prompt

    def test_render_log_content_truncation(self):
        """测试日志内容长度限制"""
        # 创建一个超过2000字符的日志内容
        long_log = "x" * 3000
        _, user_prompt = render_triage_prompt(long_log)

        # 日志内容应该被截断到2000字符
        # 检查是否包含被截断的标记或实际被截断
        assert len(user_prompt) < len(long_log) + 500  # 允许一些模板文本开销

    def test_render_empty_log_content(self):
        """测试空日志内容"""
        system_prompt, user_prompt = render_triage_prompt("")
        assert system_prompt is not None
        assert user_prompt is not None
        assert "未知" in user_prompt

    def test_render_contains_analysis_requirements(self):
        """测试渲染后的提示词包含分析要求"""
        _, user_prompt = render_triage_prompt("test error")

        assert "错误类型" in user_prompt
        assert "责任方" in user_prompt
        assert "排查顺序" in user_prompt

    def test_render_contains_json_output_format(self):
        """测试渲染后的提示词包含JSON输出格式"""
        _, user_prompt = render_triage_prompt("test error")

        assert "error_category" in user_prompt
        assert "responsibility_party" in user_prompt
        assert "triage_steps" in user_prompt
        assert "ticket_content" in user_prompt

    def test_render_chinese_characters_preserved(self):
        """测试中文内容正确保留"""
        chinese_log = "错误：连接超时，请检查网络设置"
        _, user_prompt = render_triage_prompt(chinese_log)

        assert chinese_log in user_prompt

    def test_render_special_characters(self):
        """测试特殊字符处理"""
        special_log = "Error: timeout @#$%^&*() 中文测试 <tag>"
        _, user_prompt = render_triage_prompt(special_log)

        assert special_log in user_prompt

    def test_render_hl7_format(self):
        """测试HL7格式日志"""
        hl7_log = "MSH|^~\\&|SOURCE|TARGET|202603301030||ACK|msg001|P|2.5"
        _, user_prompt = render_triage_prompt(
            hl7_log,
            format_type="HL7",
            source_system="LIS",
            target_system="HIS"
        )

        assert "HL7" in user_prompt
        assert "LIS" in user_prompt
        assert "HIS" in user_prompt
        assert "MSH" in user_prompt

    def test_render_xml_format(self):
        """测试XML格式日志"""
        xml_log = "<?xml version=\"1.0\"?><root><error>Connection refused</error></root>"
        _, user_prompt = render_triage_prompt(
            xml_log,
            format_type="XML",
            source_system="PACS",
            target_system="RIS"
        )

        assert "XML" in user_prompt
        assert "PACS" in user_prompt
        assert "RIS" in user_prompt
        assert "Connection refused" in user_prompt

    def test_render_json_format(self):
        """测试JSON格式日志"""
        json_log = '{"error": "timeout", "code": 504, "message": "Gateway Timeout"}'
        _, user_prompt = render_triage_prompt(
            json_log,
            format_type="JSON",
            source_system="EMR",
            target_system="HIS"
        )

        assert "JSON" in user_prompt
        assert "EMR" in user_prompt
        assert "HIS" in user_prompt
        assert "timeout" in user_prompt

    def test_render_multiline_log(self):
        """测试多行日志内容"""
        multiline_log = """2026-03-30 10:30:00 ERROR Connection timeout
        at com.his.integration.Connector.connect(Connector.java:100)
        at com.his.service.OrderService.process(OrderService.java:50)
        Caused by: java.net.SocketTimeoutException: Accept timeout"""
        _, user_prompt = render_triage_prompt(multiline_log)

        assert "Connection timeout" in user_prompt
        assert "SocketTimeoutException" in user_prompt

    def test_render_preserves_code_blocks(self):
        """测试渲染保留代码块格式"""
        log_with_code = "```json\n{\"error\": \"test\"}\n```"
        _, user_prompt = render_triage_prompt(log_with_code)

        # 代码块标记应该保留
        assert "```" in user_prompt


class TestPromptIntegration:
    """提示词集成测试"""

    def test_full_prompt_workflow(self):
        """测试完整提示词工作流"""
        # 模拟一个典型的HIS接口错误场景
        error_log = """MSH|^~\\&|LIS_SYSTEM|HIS_PLATFORM|20260330103000||ACK|MSG001|P|2.5
        MSA|AE|MSG001|Error: Required field PID-3 (Patient ID) is missing"""

        system_prompt, user_prompt = render_triage_prompt(
            log_content=error_log,
            format_type="HL7",
            source_system="LIS（检验系统）",
            target_system="HIS（医院信息系统）",
            error_code="200",
            timestamp="2026-03-30 10:30:00"
        )

        # 验证系统提示词
        assert "HIS接口故障归因专家" in system_prompt

        # 验证用户提示词包含所有必要信息
        assert "HL7" in user_prompt
        assert "LIS（检验系统）" in user_prompt
        assert "HIS（医院信息系统）" in user_prompt
        assert "PID-3" in user_prompt
        assert "2026-03-30 10:30:00" in user_prompt

    def test_schema_consistency_with_prompt(self):
        """测试Schema与提示词一致性"""
        # 验证提示词中包含的输出格式与Schema定义的字段一致
        _, user_prompt = render_triage_prompt("test")

        schema_fields = [
            "error_category",
            "responsibility_party",
            "triage_steps",
            "ticket_content",
            "confidence",
            "analysis_notes"
        ]

        for field in schema_fields:
            assert field in user_prompt, f"Prompt should contain {field} from schema"

    def test_ticket_content_fields_in_prompt(self):
        """测试工单内容字段在提示词中"""
        _, user_prompt = render_triage_prompt("test")

        ticket_fields = [
            "summary",
            "description",
            "possible_causes",
            "recommended_actions",
            "priority",
            "estimated_resolution_time"
        ]

        for field in ticket_fields:
            assert field in user_prompt, f"Prompt should contain ticket.{field}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])