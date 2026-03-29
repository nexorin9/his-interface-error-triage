"""
自动格式检测模块

根据内容特征判断是 HL7、XML、JSON 还是普通文本日志。
"""

from typing import Literal
import json
import re


def detect_format(content: str) -> Literal['hl7', 'xml', 'json', 'plain']:
    """
    检测日志内容格式。

    Args:
        content: 日志内容字符串

    Returns:
        格式类型: 'hl7', 'xml', 'json', 'plain'
    """
    content = content.strip()

    if not content:
        return 'plain'

    # HL7 消息通常以 MSH|^~\&| 开头
    if content.startswith('MSH|'):
        return 'hl7'

    # XML 格式检测
    if content.startswith('<?xml') or content.startswith('<'):
        # 使用 search 查找 XML 标签对（可以跨行），支持带声明的XML
        if re.search(r'<\w+[^>]*>.*?</\w+>', content, re.DOTALL):
            return 'xml'
        # 自闭合标签
        if re.search(r'<\w+[^>]*/>', content):
            return 'xml'

    # JSON 格式检测
    try:
        json.loads(content)
        return 'json'
    except json.JSONDecodeError:
        pass

    # JSON Lines 格式（每行一个JSON）
    lines = content.split('\n')
    if len(lines) > 1:
        try:
            for line in lines[:5]:  # 检查前5行
                if line.strip():
                    json.loads(line.strip())
            return 'json'
        except json.JSONDecodeError:
            pass

    return 'plain'


def detect_encoding(content: bytes) -> str:
    """
    检测文件编码。

    Args:
        content: 原始字节内容

    Returns:
        编码类型: 'utf-8' 或 'gbk'
    """
    try:
        content.decode('utf-8')
        return 'utf-8'
    except UnicodeDecodeError:
        return 'gbk'


class AutoFormatDetector:
    """
    自动格式检测器封装类。
    """

    def __init__(self):
        self.supported_formats = ['hl7', 'xml', 'json', 'plain']

    def detect(self, content: str) -> Literal['hl7', 'xml', 'json', 'plain']:
        """检测内容格式"""
        return detect_format(content)

    def detect_from_bytes(self, content: bytes) -> tuple[Literal['hl7', 'xml', 'json', 'plain'], str]:
        """
        从字节内容检测格式和编码。

        Returns:
            (格式类型, 编码)
        """
        encoding = detect_encoding(content)
        text = content.decode(encoding)
        fmt = detect_format(text)
        return fmt, encoding


class MultiFormatParser:
    """
    多格式解析器封装类。

    自动检测日志格式并调用对应的解析器。
    """

    def __init__(self):
        self.detector = AutoFormatDetector()
        self.hl7_parser = HL7Parser()
        self.xml_parser = XmlLogParser()
        self.json_parser = JsonLogParser()

    def parse(self, content: str):
        """
        自动检测格式并解析内容。

        Args:
            content: 日志内容字符串

        Returns:
            解析结果，类型取决于内容格式:
            - HL7: HL7Message
            - XML: List[XmlLogEntry]
            - JSON: List[JsonLogEntry]
            - Plain: str (原始文本)
        """
        fmt = self.detector.detect(content)

        if fmt == 'hl7':
            return self.hl7_parser.parse(content)
        elif fmt == 'xml':
            return self.xml_parser.parse(content)
        elif fmt == 'json':
            return self.json_parser.parse(content)
        else:
            return content

    def parse_with_format(self, content: str):
        """
        检测格式并解析，返回格式信息。

        Args:
            content: 日志内容字符串

        Returns:
            (解析结果, 格式类型)
        """
        fmt = self.detector.detect(content)
        result = self.parse(content)
        return result, fmt

    def parse_bytes(self, content: bytes):
        """
        从字节内容自动检测格式并解析。

        Args:
            content: 原始字节内容

        Returns:
            (解析结果, 格式类型, 编码)
        """
        fmt, encoding = self.detector.detect_from_bytes(content)
        text = content.decode(encoding)

        if fmt == 'hl7':
            return self.hl7_parser.parse(text), fmt, encoding
        elif fmt == 'xml':
            return self.xml_parser.parse(text), fmt, encoding
        elif fmt == 'json':
            return self.json_parser.parse(text), fmt, encoding
        else:
            return text, fmt, encoding


# 延迟导入，避免循环依赖
from his_triage.parsers.hl7_parser import HL7Parser
from his_triage.parsers.xml_parser import XmlLogParser
from his_triage.parsers.json_parser import JsonLogParser
