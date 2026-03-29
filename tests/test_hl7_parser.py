"""
HL7消息解析器单元测试
"""

import pytest
import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from his_triage.parsers.hl7_parser import (
    HL7Segment,
    HL7Message,
    HL7Parser,
)


class TestHL7Segment:
    """测试 HL7Segment 类"""

    def test_segment_creation(self):
        """测试段创建"""
        segment = HL7Segment(
            type="MSH",
            fields=["MSH", "^~\\&", "HIS", "HOSPITAL"],
            raw="MSH|^~\\&|HIS|HOSPITAL"
        )
        assert segment.type == "MSH"
        assert len(segment.fields) == 4
        assert segment.raw == "MSH|^~\\&|HIS|HOSPITAL"

    def test_segment_fields(self):
        """测试段字段"""
        segment = HL7Segment(
            type="ERR",
            fields=["ERR", "", "", "207", "PATIENT_ID", "Invalid patient identifier"],
            raw="ERR|||207^PATIENT_ID^99新增|||Invalid patient identifier"
        )
        assert segment.type == "ERR"
        assert segment.fields[3] == "207"


class TestHL7Message:
    """测试 HL7Message 类"""

    def test_message_creation(self):
        """测试消息创建"""
        segments = [
            HL7Segment("MSH", ["MSH"], "MSH|^~\\&|"),
        ]
        message = HL7Message(
            segments=segments,
            raw="MSH|^~\\&|"
        )
        assert len(message.segments) == 1
        assert message.raw == "MSH|^~\\&|"

    def test_message_with_msh(self):
        """测试带MSH段的消息"""
        segments = [
            HL7Segment("MSH", ["MSH"], "MSH|^~\\&|"),
        ]
        msh_data = {
            'source_system': 'HIS',
            'target_system': 'LIS',
            'timestamp': '202603301200',
        }
        message = HL7Message(
            segments=segments,
            msh=msh_data,
            raw="MSH|^~\\&|HIS|LIS|202603301200"
        )
        assert message.msh is not None
        assert message.msh['source_system'] == 'HIS'
        assert message.msh['target_system'] == 'LIS'

    def test_message_with_err(self):
        """测试带ERR段的消息"""
        segments = []
        err_data = {
            'error_code': '207',
            'error_location': 'PID-3',
            'error_description': 'Invalid patient identifier',
        }
        message = HL7Message(
            segments=segments,
            err=err_data,
        )
        assert message.err is not None
        assert message.err['error_code'] == '207'

    def test_message_raw_preservation(self):
        """测试原始文本保留"""
        raw_text = "MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4"
        message = HL7Message(segments=[], raw=raw_text)
        assert message.raw == raw_text


class TestHL7Parser:
    """测试 HL7Parser 类"""

    def test_parser_init(self):
        """测试解析器初始化"""
        parser = HL7Parser()
        assert parser.SEGMENT_SEP == "\r"
        assert parser.FIELD_SEP == "|"
        assert parser.COMPONENT_SEP == "^"

    def test_parse_simple_msh(self):
        """测试解析简单MSH消息"""
        parser = HL7Parser()
        text = "MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4"

        message = parser.parse(text)

        assert message.msh is not None
        assert message.msh['source_system'] == 'HIS'
        assert message.msh['target_system'] == 'LIS'
        assert message.msh['timestamp'] == '202603301200'
        assert message.msh['message_type'] == 'ORU^R01'
        assert message.raw == text

    def test_parse_msh_with_components(self):
        """测试解析带组件的MSH字段"""
        parser = HL7Parser()
        text = "MSH|^~\\&|HIS^系统|HOSPITAL|LIS^科室|HOSPITAL|202603301200"

        message = parser.parse(text)

        assert message.msh is not None
        assert message.msh['source_system'] == 'HIS'  # 取第一个组件

    def test_parse_err_segment(self):
        """测试解析ERR段"""
        parser = HL7Parser()
        text = """MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4
ERR|||207|PID-3|99新增|||Invalid patient identifier"""

        message = parser.parse(text)

        assert message.err is not None
        assert message.err['error_code'] == '207'
        assert message.err['error_location'] == 'PID-3'
        assert message.err['error_description'] == 'Invalid patient identifier'

    def test_parse_err_with_raw(self):
        """测试ERR段原始文本保留"""
        parser = HL7Parser()
        err_line = "ERR|||207|PID-3|99新增|||Invalid patient identifier"
        text = f"MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4\r{err_line}"

        message = parser.parse(text)

        assert message.err is not None
        assert message.err['raw'] == err_line

    def test_parse_pid_segment(self):
        """测试解析PID段"""
        parser = HL7Parser()
        text = """MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4
PID|||12345^99新增^MR||张三^李四||19800101|M"""

        message = parser.parse(text)

        assert message.pid is not None
        assert message.pid['patient_id'] == '12345'

    def test_parse_multiline_message(self):
        """测试解析多段HL7消息"""
        parser = HL7Parser()
        text = """MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4
PID|||12345^99新增^MR||张三||19800101|M
ERR|||207|PID-3|99新增|||Invalid patient identifier"""

        message = parser.parse(text)

        assert len(message.segments) == 3
        assert message.msh is not None
        assert message.pid is not None
        assert message.err is not None

    def test_parse_with_different_line_endings(self):
        """测试不同换行符处理"""
        parser = HL7Parser()

        # Unix换行
        text_unix = "MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200\nERR|||207|PID-3|||error"
        message_unix = parser.parse(text_unix)
        assert message_unix.err is not None

        # Windows换行
        text_windows = "MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200\r\nERR|||207|PID-3|||error"
        message_windows = parser.parse(text_windows)
        assert message_windows.err is not None

    def test_parse_empty_fields(self):
        """测试空字段处理"""
        parser = HL7Parser()
        text = "MSH|^~\\&|||HOSPITAL|||202603301200"

        message = parser.parse(text)

        assert message.msh is not None
        assert message.msh['source_system'] == ''  # 空字段
        assert message.msh['target_system'] == 'HOSPITAL'

    def test_parse_missing_segments(self):
        """测试只有MSH段"""
        parser = HL7Parser()
        text = "MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4"

        message = parser.parse(text)

        assert message.msh is not None
        assert message.err is None
        assert message.pid is None

    def test_parse_real_error_scenario(self):
        """测试真实错误场景：患者ID无效"""
        parser = HL7Parser()
        text = """MSH|^~\\&|HIS^信息科|HOSPITAL|LIS^检验科|HOSPITAL|20260330120000||ORU^R01|MSG001|P|2.4
PID|||99999^99新增^MR||王五||19750501|M
ERR|||207|PID-3|99新增|||患者ID无效，请核实后重新上传"""

        message = parser.parse(text)

        assert message.msh is not None
        assert message.msh['source_system'] == 'HIS'
        assert message.msh['message_type'] == 'ORU^R01'
        assert message.pid is not None
        assert message.pid['patient_id'] == '99999'
        assert message.err is not None
        assert message.err['error_code'] == '207'
        assert message.err['error_location'] == 'PID-3'
        assert '患者ID无效' in message.err['error_description']

    def test_parse_timeout_error(self):
        """测试超时错误场景"""
        parser = HL7Parser()
        text = """MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ACK^R01|MSG001|P|2.4
ERR|||204|MSH-10|99新增|||连接超时，系统未在规定时间内响应"""

        message = parser.parse(text)

        assert message.err is not None
        assert message.err['error_code'] == '204'
        assert message.err['error_location'] == 'MSH-10'
        assert '超时' in message.err['error_description']

    def test_parse_connection_refused(self):
        """测试连接拒绝错误"""
        parser = HL7Parser()
        text = """MSH|^~\\&|HIS|HOSPITAL|EMR|HOSPITAL|202603301200||ACK^R01|MSG002|P|2.4
ERR|||102|MSH-7|99新增|||连接被拒绝，请检查目标系统是否在线"""

        message = parser.parse(text)

        assert message.err is not None
        assert message.err['error_code'] == '102'
        assert '拒绝' in message.err['error_description']

    def test_get_component_with_index_out_of_range(self):
        """测试索引超出范围"""
        parser = HL7Parser()
        fields = ["MSH", "^~\\&", "HIS"]

        result = parser._get_component(fields, 10)
        assert result == ""

    def test_get_component_with_component_separator(self):
        """测试带组件分隔符的字段"""
        parser = HL7Parser()
        fields = ["MSH", "^~\\&", "HIS^系统^A"]

        result = parser._get_component(fields, 2)
        assert result == "HIS"

    def test_segments_list_preserved(self):
        """测试所有段都被保留在segments列表中"""
        parser = HL7Parser()
        text = """MSH|^~\\&|HIS|HOSPITAL|LIS|HOSPITAL|202603301200||ORU^R01|12345|P|2.4
PID|||12345|||张三
ERR|||207|PID-3|||error"""

        message = parser.parse(text)

        assert len(message.segments) == 3
        assert message.segments[0].type == "MSH"
        assert message.segments[1].type == "PID"
        assert message.segments[2].type == "ERR"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])