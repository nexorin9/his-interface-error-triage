"""
HIS Interface Error Triage - HIS接口错误智能归因工单生成器

分析HIS集成平台接口报错日志，用LLM按「业务语义+可能责任方+建议排查顺序」
自动分类，生成可直接粘贴进ITSM的工单说明。
"""

__version__ = "1.0.0"
__author__ = "HIS Tools"

from his_triage.triage.engine import TriageEngine
from his_triage.parsers import HL7Parser, XmlLogParser, JsonLogParser, AutoFormatDetector
from his_triage.triage.engine import TriageResult

__all__ = [
    "TriageEngine",
    "HL7Parser",
    "XmlLogParser",
    "JsonLogParser",
    "AutoFormatDetector",
    "TriageResult",
]
