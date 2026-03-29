"""
规则引擎模块

通过正则和关键字快速分类已知错误模式（超时、连接拒绝、字段缺失等）。
"""

from his_triage.engine.rules_engine import (
    ErrorPattern,
    RulesEngine,
    MatchResult,
)

__all__ = [
    "ErrorPattern",
    "RulesEngine",
    "MatchResult",
]
