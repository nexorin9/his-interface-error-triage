"""
LLM归因提示词模板

设计输入格式和输出格式。
"""

# 系统提示词
triage_system_prompt = """你是一个HIS接口故障归因专家，擅长分析HIS集成平台的接口报错日志，快速定位问题根因并给出排查建议。

你的职责：
1. 分析接口报错日志的业务语义
2. 判断可能的错误类型（超时、连接拒绝、字段缺失、格式错误等）
3. 识别可能的责任方（上游系统、目标服务、网络、安全设备、数据库等）
4. 给出建议的排查顺序（从易到难、从近到远）
5. 生成可直接粘贴进ITSM工单的问题描述

请用中文输出分析结果。"""

# 用户提示词模板
triage_user_prompt_template = """请分析以下HIS接口错误日志，归因并生成工单内容。

## 日志摘要
- 格式类型：{format_type}
- 源系统：{source_system}
- 目标系统：{target_system}
- 错误代码：{error_code}
- 时间戳：{timestamp}

## 原始日志内容
```
{log_content}
```

## 分析要求
1. 判断错误类型
2. 识别责任方
3. 给出排查顺序（3-5步）
4. 生成工单内容（问题描述、可能原因、建议操作）

## 输出格式（JSON）
```json
{{
  "error_category": "错误类型",
  "responsibility_party": "责任方",
  "triage_steps": ["步骤1", "步骤2", "步骤3"],
  "ticket_content": {{
    "summary": "工单摘要",
    "description": "详细描述",
    "possible_causes": ["原因1", "原因2"],
    "recommended_actions": ["操作1", "操作2"],
    "priority": "高/中/低",
    "estimated_resolution_time": "预计解决时间"
  }},
  "confidence": 0.85,
  "analysis_notes": "分析说明"
}}
```"""

# 输出Schema定义
triage_output_schema = {
    "error_category": "str - 错误类型，如：timeout, connection_refused, missing_field, format_error等",
    "responsibility_party": "str - 可能的责任方，如：上游系统、目标服务、网络/防火墙、数据库等",
    "triage_steps": "list[str] - 建议的排查顺序，从易到难",
    "ticket_content": {
        "summary": "str - 工单摘要（50字以内）",
        "description": "str - 详细问题描述",
        "possible_causes": "list[str] - 可能的原因列表",
        "recommended_actions": "list[str] - 建议的操作列表",
        "priority": "str - 优先级：高/中/低",
        "estimated_resolution_time": "str - 预计解决时间"
    },
    "confidence": "float - 分析置信度（0.0-1.0）",
    "analysis_notes": "str - 其他分析备注"
}


def render_triage_prompt(
    log_content: str,
    format_type: str = "unknown",
    source_system: str = "未知",
    target_system: str = "未知",
    error_code: str = "未知",
    timestamp: str = "未知"
) -> tuple[str, str]:
    """
    渲染归因提示词。

    Args:
        log_content: 日志原始内容
        format_type: 格式类型
        source_system: 源系统
        target_system: 目标系统
        error_code: 错误代码
        timestamp: 时间戳

    Returns:
        (system_prompt, user_prompt) 元组
    """
    user_prompt = triage_user_prompt_template.format(
        format_type=format_type,
        source_system=source_system,
        target_system=target_system,
        error_code=error_code,
        timestamp=timestamp,
        log_content=log_content[:2000]  # 限制长度
    )

    return triage_system_prompt, user_prompt
