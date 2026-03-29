"""
日志格式解析器模块

支持 HL7、XML、JSON 和普通文本日志的自动检测与解析。
"""

from his_triage.parsers.auto_detect import AutoFormatDetector, MultiFormatParser, detect_format, detect_encoding
from his_triage.parsers.hl7_parser import HL7Parser, HL7Message, HL7Segment
from his_triage.parsers.xml_parser import XmlLogParser, XmlLogEntry
from his_triage.parsers.json_parser import JsonLogParser, JsonLogEntry

__all__ = [
    "AutoFormatDetector",
    "MultiFormatParser",
    "detect_format",
    "detect_encoding",
    "HL7Parser",
    "HL7Message",
    "HL7Segment",
    "XmlLogParser",
    "XmlLogEntry",
    "JsonLogParser",
    "JsonLogEntry",
]
