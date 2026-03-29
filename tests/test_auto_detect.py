"""
自动格式检测模块单元测试
"""

import pytest
import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from his_triage.parsers.auto_detect import (
    detect_format,
    detect_encoding,
    AutoFormatDetector,
    MultiFormatParser,
)


class TestDetectFormat:
    """测试 detect_format 函数"""

    def test_detect_hl7(self):
        """检测 HL7 格式"""
        hl7_content = "MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4"
        assert detect_format(hl7_content) == 'hl7'

    def test_detect_xml(self):
        """检测 XML 格式"""
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<root>
    <error>test error</error>
</root>"""
        assert detect_format(xml_content) == 'xml'

    def test_detect_json(self):
        """检测 JSON 格式"""
        json_content = '{"timestamp": "2026-03-30", "error": "connection timeout"}'
        assert detect_format(json_content) == 'json'

    def test_detect_json_lines(self):
        """检测 JSON Lines 格式"""
        json_lines = '{"timestamp": "2026-03-30", "error": "error1"}\n{"timestamp": "2026-03-30", "error": "error2"}'
        assert detect_format(json_lines) == 'json'

    def test_detect_plain(self):
        """检测普通文本格式"""
        plain_content = "This is a plain text log entry without any specific format."
        assert detect_format(plain_content) == 'plain'

    def test_detect_empty(self):
        """检测空内容"""
        assert detect_format("") == 'plain'
        assert detect_format("   ") == 'plain'

    def test_detect_single_tag_xml(self):
        """检测单标签 XML"""
        xml_content = "<error>connection timeout</error>"
        assert detect_format(xml_content) == 'xml'

    def test_detect_self_closing_xml(self):
        """检测自闭合 XML 标签"""
        xml_content = "<error/>"
        assert detect_format(xml_content) == 'xml'


class TestDetectEncoding:
    """测试 detect_encoding 函数"""

    def test_detect_utf8(self):
        """检测 UTF-8 编码"""
        content = "测试内容".encode('utf-8')
        assert detect_encoding(content) == 'utf-8'

    def test_detect_gbk(self):
        """检测 GBK 编码"""
        content = "测试内容".encode('gbk')
        assert detect_encoding(content) == 'gbk'

    def test_detect_ascii(self):
        """检测 ASCII 编码"""
        content = b"hello world"
        assert detect_encoding(content) == 'utf-8'


class TestAutoFormatDetector:
    """测试 AutoFormatDetector 类"""

    def test_detector_init(self):
        """测试检测器初始化"""
        detector = AutoFormatDetector()
        assert 'hl7' in detector.supported_formats
        assert 'xml' in detector.supported_formats
        assert 'json' in detector.supported_formats
        assert 'plain' in detector.supported_formats

    def test_detector_detect(self):
        """测试检测方法"""
        detector = AutoFormatDetector()
        assert detector.detect("MSH|") == 'hl7'
        assert detector.detect('{"test": 1}') == 'json'
        assert detector.detect('<root></root>') == 'xml'

    def test_detector_detect_from_bytes(self):
        """测试字节内容检测"""
        detector = AutoFormatDetector()
        content = '{"test": 1}'.encode('utf-8')
        fmt, encoding = detector.detect_from_bytes(content)
        assert fmt == 'json'
        assert encoding == 'utf-8'


class TestMultiFormatParser:
    """测试 MultiFormatParser 类"""

    def test_parser_init(self):
        """测试解析器初始化"""
        parser = MultiFormatParser()
        assert parser.detector is not None
        assert parser.hl7_parser is not None
        assert parser.xml_parser is not None
        assert parser.json_parser is not None

    def test_parse_hl7(self):
        """测试解析 HL7 格式"""
        parser = MultiFormatParser()
        hl7_content = "MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4"

        result = parser.parse(hl7_content)
        assert result is not None
        assert hasattr(result, 'msh')
        assert result.msh['source_system'] == 'HIS'

    def test_parse_xml(self):
        """测试解析 XML 格式"""
        parser = MultiFormatParser()
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<root>
    <timestamp>2026-03-30</timestamp>
    <errorCode>E001</errorCode>
    <errorMessage>connection timeout</errorMessage>
</root>"""

        result = parser.parse(xml_content)
        assert isinstance(result, list)
        assert len(result) > 0
        assert result[0].error_code == 'E001'
        assert result[0].error_message == 'connection timeout'

    def test_parse_json(self):
        """测试解析 JSON 格式"""
        parser = MultiFormatParser()
        json_content = '{"timestamp": "2026-03-30", "errorCode": "E001", "errorMessage": "timeout"}'

        result = parser.parse(json_content)
        assert isinstance(result, list)
        assert len(result) > 0
        assert result[0].error_code == 'E001'

    def test_parse_json_lines(self):
        """测试解析 JSON Lines 格式"""
        parser = MultiFormatParser()
        json_lines = '{"timestamp": "2026-03-30", "errorCode": "E001"}\n{"timestamp": "2026-03-30", "errorCode": "E002"}'

        result = parser.parse(json_lines)
        assert isinstance(result, list)
        assert len(result) == 2

    def test_parse_plain(self):
        """测试解析普通文本"""
        parser = MultiFormatParser()
        plain_content = "This is a plain text log entry."

        result = parser.parse(plain_content)
        assert result == plain_content

    def test_parse_with_format(self):
        """测试带格式信息的解析"""
        parser = MultiFormatParser()
        json_content = '{"test": 1}'

        result, fmt = parser.parse_with_format(json_content)
        assert fmt == 'json'
        assert isinstance(result, list)

    def test_parse_bytes(self):
        """测试字节内容解析"""
        parser = MultiFormatParser()
        content = '{"timestamp": "2026-03-30", "errorCode": "E001"}'.encode('utf-8')

        result, fmt, encoding = parser.parse_bytes(content)
        assert fmt == 'json'
        assert encoding == 'utf-8'
        assert isinstance(result, list)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])