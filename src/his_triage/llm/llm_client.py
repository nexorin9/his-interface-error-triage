"""
LLM调用封装模块

支持真实API调用和mock模式。
"""

import json
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


@dataclass
class TriageResult:
    """归因结果"""
    error_category: str = ""
    responsibility_party: str = ""
    triage_steps: List[str] = field(default_factory=list)
    ticket_content: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    analysis_notes: str = ""
    raw_response: str = ""

    def to_dict(self) -> dict:
        return {
            'error_category': self.error_category,
            'responsibility_party': self.responsibility_party,
            'triage_steps': self.triage_steps,
            'ticket_content': self.ticket_content,
            'confidence': self.confidence,
            'analysis_notes': self.analysis_notes,
        }


class LLMClient(ABC):
    """LLM客户端抽象基类"""

    @abstractmethod
    def call_triage(self, system_prompt: str, user_prompt: str) -> TriageResult:
        """调用LLM进行归因分析"""
        pass


class MockLLMClient(LLMClient):
    """
    Mock LLM客户端 - 返回预设的归因结果
    """

    def __init__(self):
        self._mock_results = [
            TriageResult(
                error_category="timeout",
                responsibility_party="网络/防火墙",
                triage_steps=[
                    "检查网络连通性（ping）",
                    "检查防火墙规则",
                    "检查目标服务端口",
                    "查看是否有安全设备拦截"
                ],
                ticket_content={
                    "summary": "接口连接超时",
                    "description": "调用目标系统接口时发生连接超时",
                    "possible_causes": ["网络不可达", "防火墙拦截", "目标服务无响应", "连接数满"],
                    "recommended_actions": ["检查网络连通性", "检查防火墙日志", "确认目标服务状态"],
                    "priority": "高",
                    "estimated_resolution_time": "30分钟"
                },
                confidence=0.92,
                analysis_notes="根据超时特征判断"
            ),
            TriageResult(
                error_category="missing_field",
                responsibility_party="上游系统/数据提供方",
                triage_steps=[
                    "查看日志确认缺失字段",
                    "联系上游系统确认字段提供",
                    "检查接口文档",
                    "如需紧急处理可临时设置默认值"
                ],
                ticket_content={
                    "summary": "接口字段缺失",
                    "description": "调用接口时必填字段缺失",
                    "possible_causes": ["上游系统未提供字段", "字段名称不一致", "接口版本不匹配"],
                    "recommended_actions": ["确认上游系统接口规范", "同步字段映射", "更新接口文档"],
                    "priority": "中",
                    "estimated_resolution_time": "2小时"
                },
                confidence=0.88,
                analysis_notes="根据错误消息中的字段信息判断"
            ),
        ]

    def call_triage(self, system_prompt: str, user_prompt: str) -> TriageResult:
        """返回预设结果"""
        import random
        result = random.choice(self._mock_results)
        result.raw_response = f"[Mock] system_prompt: {system_prompt[:100]}..., user_prompt: {user_prompt[:100]}..."
        return result


class AnthropicLLMClient(LLMClient):
    """
    Anthropic API 客户端
    """

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-5-haiku-20241022"):
        """
        初始化Anthropic客户端。

        Args:
            api_key: API密钥，如果为None则从环境变量ANTHROPIC_API_KEY读取
            model: 模型名称
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        self.model = model
        self._client = None

    def _get_client(self):
        """获取Anthropic客户端"""
        if self._client is None:
            try:
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.api_key)
            except ImportError:
                raise ImportError("请安装anthropic包: pip install anthropic")
        return self._client

    def call_triage(self, system_prompt: str, user_prompt: str) -> TriageResult:
        """调用Anthropic API进行归因分析"""
        if not self.api_key:
            raise ValueError("需要设置ANTHROPIC_API_KEY环境变量或传入api_key参数")

        client = self._get_client()

        response = client.messages.create(
            model=self.model,
            max_tokens=1024,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_prompt}
            ]
        )

        return self.parse_triage_response(response.content[0].text)

    def parse_triage_response(self, raw: str) -> TriageResult:
        """解析LLM响应"""
        result = TriageResult(raw_response=raw)

        try:
            # 尝试提取JSON
            json_match = None
            for line in raw.split('\n'):
                if line.strip().startswith('{'):
                    json_match = line
                    break

            if json_match:
                # 找到JSON开始位置
                start = raw.find('```json')
                if start != -1:
                    start = raw.find('```json') + 7
                    end = raw.find('```', start)
                    if end != -1:
                        json_str = raw[start:end].strip()
                    else:
                        json_str = raw[start:].strip()
                else:
                    start = raw.find('{')
                    end = raw.rfind('}') + 1
                    if start != -1 and end != -1:
                        json_str = raw[start:end]
                    else:
                        json_str = json_match

                data = json.loads(json_str)

                result.error_category = data.get('error_category', '')
                result.responsibility_party = data.get('responsibility_party', '')
                result.triage_steps = data.get('triage_steps', [])
                result.ticket_content = data.get('ticket_content', {})
                result.confidence = data.get('confidence', 0.0)
                result.analysis_notes = data.get('analysis_notes', '')

        except (json.JSONDecodeError, KeyError) as e:
            # 解析失败，返回原始文本
            result.analysis_notes = f"JSON解析失败: {e}, 原始响应: {raw[:500]}"

        return result


def from_env() -> LLMClient:
    """
    工厂方法 - 从环境变量自动选择客户端类型。

    Returns:
        LLMClient实例 - 如果有ANTHROPIC_API_KEY则使用真实客户端，否则使用mock
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if api_key:
        return AnthropicLLMClient(api_key=api_key)
    else:
        return MockLLMClient()
