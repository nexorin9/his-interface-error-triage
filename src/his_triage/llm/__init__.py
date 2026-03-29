"""
LLM调用封装模块

支持真实API调用和mock模式，便于测试和演示。
"""

from his_triage.llm.llm_client import (
    LLMClient,
    AnthropicLLMClient,
    MockLLMClient,
    TriageResult,
    from_env,
)
from his_triage.llm.triage_prompt import (
    triage_system_prompt,
    triage_user_prompt_template,
    triage_output_schema,
    render_triage_prompt,
)

__all__ = [
    "LLMClient",
    "AnthropicLLMClient",
    "MockLLMClient",
    "TriageResult",
    "from_env",
    "triage_system_prompt",
    "triage_user_prompt_template",
    "triage_output_schema",
    "render_triage_prompt",
]
