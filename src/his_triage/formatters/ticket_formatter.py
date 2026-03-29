"""
工单格式化模块

将归因结果格式化为可直接粘贴进ITSM的工单说明。
"""

import json
import random
from typing import Any, Dict, List

from his_triage.triage.engine import TriageResult


class TicketFormatter:
    """
    工单格式化器类

    将归因结果格式化为可直接粘贴进ITSM的工单说明文本。
    支持纯文本、Markdown、JSON三种输出格式。
    """

    # 历史类似问题Mock数据
    _MOCK_HISTORICAL_ISSUES = [
        {
            "id": "HIS-2024-0892",
            "error_type": "timeout",
            "description": "HIS访问PACS影像服务连接超时",
            "solution": "重启PACS服务并检查防火墙规则",
            "resolution_time": "45分钟",
        },
        {
            "id": "HIS-2024-0756",
            "error_type": "timeout",
            "description": "LIS系统访问中间件超时",
            "solution": "中间件连接池配置优化",
            "resolution_time": "30分钟",
        },
        {
            "id": "HIS-2024-0681",
            "error_type": "missing_field",
            "description": "电子病历接口缺少患者联系方式",
            "solution": "补充数据采集并重新推送",
            "resolution_time": "1小时",
        },
        {
            "id": "HIS-2024-0599",
            "error_type": "connection_refused",
            "description": "医保接口连接被拒绝",
            "solution": "检查医保专网连接和端口配置",
            "resolution_time": "20分钟",
        },
    ]

    def format_plain(self, result: TriageResult) -> str:
        """
        纯文本格式。

        Args:
            result: 归因结果

        Returns:
            纯文本工单内容
        """
        lines = [
            "=" * 60,
            "HIS接口错误归因工单",
            "=" * 60,
            "",
            f"【错误类型】{result.final_category}",
            f"【可能责任方】{result.final_responsibility}",
            f"【置信度】{result.confidence:.0%}",
            f"【日志格式】{result.format_type}",
            "",
            "-" * 40,
            "【建议排查步骤】",
        ]

        for i, step in enumerate(result.final_steps, 1):
            lines.append(f"  {i}. {step}")

        lines.extend([
            "",
            "-" * 40,
            "【工单内容】",
            result.ticket_text,
            "",
            "=" * 60,
        ])

        # 添加历史类似问题（如果有）
        historical = self._get_historical_issues(result.final_category)
        if historical:
            lines.extend([
                "",
                "-" * 40,
                "【历史类似问题】",
            ])
            for issue in historical[:2]:  # 最多显示2条
                lines.append(f"  [{issue['id']}] {issue['description']}")
                lines.append(f"    解决方式: {issue['solution']}")

        return '\n'.join(lines)

    def format_markdown(self, result: TriageResult) -> str:
        """
        Markdown格式。

        Args:
            result: 归因结果

        Returns:
            Markdown格式工单内容
        """
        steps_md = '\n'.join(f'{i}. {step}' for i, step in enumerate(result.final_steps, 1))

        # 历史类似问题
        historical_md = ""
        historical = self._get_historical_issues(result.final_category)
        if historical:
            historical_md = "\n## 历史类似问题\n\n"
            for issue in historical[:2]:
                historical_md += f"- **[{issue['id']}]** {issue['description']}\n"
                historical_md += f"  - 解决方式: {issue['solution']}\n"
                historical_md += f"  - 解决时间: {issue['resolution_time']}\n"

        return f"""# HIS接口错误归因工单

## 基本信息

| 项目 | 内容 |
|------|------|
| 错误类型 | {result.final_category} |
| 可能责任方 | {result.final_responsibility} |
| 置信度 | {result.confidence:.0%} |
| 日志格式 | {result.format_type} |
| 使用LLM分析 | {'是' if result.used_llm else '否'} |

## 建议排查步骤

{steps_md}

## 工单内容

{result.ticket_text}
{historical_md}
---

*本工单由HIS接口错误智能归因工单生成器自动生成*
"""

    def format_json(self, result: TriageResult) -> str:
        """
        JSON格式（可对接ITSM API）。

        Args:
            result: 归因结果

        Returns:
            JSON格式工单内容
        """
        ticket_data: Dict[str, Any] = {
            "error_category": result.final_category,
            "responsibility_party": result.final_responsibility,
            "confidence": result.confidence,
            "format_type": result.format_type,
            "used_llm": result.used_llm,
            "triage_steps": result.final_steps,
            "ticket_content": result.ticket_text,
            "log_entry": result.log_entry,
        }

        if result.rule_match:
            ticket_data["rule_match"] = {
                "pattern_name": result.rule_match.pattern.name,
                "confidence": result.rule_match.confidence,
            }

        if result.llm_result:
            ticket_data["llm_analysis"] = result.llm_result.to_dict()

        # 添加历史类似问题
        historical = self._get_historical_issues(result.final_category)
        if historical:
            ticket_data["historical_issues"] = historical[:2]

        return json.dumps(ticket_data, ensure_ascii=False, indent=2)

    def format(self, result: TriageResult, format_type: str = "plain") -> str:
        """
        格式化归因结果为工单。

        Args:
            result: 归因结果
            format_type: 格式类型 (plain/markdown/json)

        Returns:
            格式化后的工单内容
        """
        if format_type == "markdown":
            return self.format_markdown(result)
        elif format_type == "json":
            return self.format_json(result)
        else:
            return self.format_plain(result)

    def _get_historical_issues(self, error_category: str) -> List[Dict[str, Any]]:
        """
        获取历史类似问题（Mock）。

        Args:
            error_category: 错误类型

        Returns:
            历史问题列表
        """
        if not error_category:
            return []

        # 简单匹配：error_category 可能包含在 historical issue 的 error_type 中
        matches = [
            issue for issue in self._MOCK_HISTORICAL_ISSUES
            if error_category.lower() in issue["error_type"].lower()
            or issue["error_type"].lower() in error_category.lower()
        ]

        # 如果没有精确匹配，随机返回1-2条作为演示
        if not matches:
            return random.sample(self._MOCK_HISTORICAL_ISSUES, min(1, len(self._MOCK_HISTORICAL_ISSUES)))

        return matches


# 保留独立函数以保持向后兼容
def format_plain(result: TriageResult) -> str:
    """纯文本格式（独立函数）"""
    return TicketFormatter().format_plain(result)


def format_markdown(result: TriageResult) -> str:
    """Markdown格式（独立函数）"""
    return TicketFormatter().format_markdown(result)


def format_json(result: TriageResult) -> str:
    """JSON格式（独立函数）"""
    return TicketFormatter().format_json(result)
