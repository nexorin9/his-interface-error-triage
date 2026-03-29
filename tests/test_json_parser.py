"""
JSON日志解析器单元测试

测试JsonLogParser对各种JSON格式日志的解析能力。
"""

import sys
sys.path.insert(0, 'src')

import pytest
from his_triage.parsers.json_parser import JsonLogParser, JsonLogEntry


class TestJsonLogParser:
    """JsonLogParser测试类"""

    def setup_method(self):
        """每个测试方法前创建新的解析器实例"""
        self.parser = JsonLogParser()

    # ===== 基本解析测试 =====

    def test_parse_simple_json(self):
        """测试简单JSON解析"""
        json_str = '''{"timestamp": "2024-01-15 10:30:00", "sourceSystem": "HIS", "targetSystem": "LIS", "errorCode": "1001", "errorMessage": "Connection timeout"}'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        e = entries[0]
        assert e.timestamp == "2024-01-15 10:30:00"
        assert e.standardized_timestamp == "2024-01-15 10:30:00"
        assert e.source_system == "HIS"
        assert e.target_system == "LIS"
        assert e.error_code == "1001"
        assert e.error_message == "Connection timeout"
        assert e.raw_json != ""

    def test_parse_json_array(self):
        """测试JSON数组解析"""
        json_str = '''[
            {"timestamp": "2024-01-15 10:30:00", "errorCode": "E001", "errorMessage": "Error 1"},
            {"timestamp": "2024-01-15 10:31:00", "errorCode": "E002", "errorMessage": "Error 2"}
        ]'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 2
        assert entries[0].error_code == "E001"
        assert entries[1].error_code == "E002"

    def test_parse_json_lines(self):
        """测试JSON Lines格式解析"""
        json_str = '''{"timestamp": "2024-01-15 10:30:00", "errorCode": "E001", "errorMessage": "Error 1"}
{"timestamp": "2024-01-15 10:31:00", "errorCode": "E002", "errorMessage": "Error 2"}
{"timestamp": "2024-01-15 10:32:00", "errorCode": "E003", "errorMessage": "Error 3"}'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 3
        assert entries[0].error_code == "E001"
        assert entries[1].error_code == "E002"
        assert entries[2].error_code == "E003"

    def test_parse_with_whitespace(self):
        """测试带空白字符的JSON解析"""
        json_str = '''
        {
            "timestamp": "2024-01-15 10:30:00",
            "errorMessage": "Test error"
        }
        '''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        assert entries[0].error_message == "Test error"

    # ===== 字段变体名称测试 =====

    def test_parse_alternative_field_names(self):
        """测试不同字段名称变体"""
        # time (timestamp的替代)
        json1 = '{"time": "2024-01-15 10:30:00"}'
        entries1 = self.parser.parse(json1)
        assert entries1[0].timestamp == "2024-01-15 10:30:00"

        # @timestamp (Elasticsearch风格)
        json2 = '{"@timestamp": "2024-01-15T10:30:00"}'
        entries2 = self.parser.parse(json2)
        assert entries2[0].timestamp == "2024-01-15T10:30:00"

        # logTime
        json3 = '{"logTime": "2024-01-15 10:30:00"}'
        entries3 = self.parser.parse(json3)
        assert entries3[0].timestamp == "2024-01-15 10:30:00"

        # createTime
        json4 = '{"createTime": "2024-01-15 10:30:00"}'
        entries4 = self.parser.parse(json4)
        assert entries4[0].timestamp == "2024-01-15 10:30:00"

        # datetime
        json5 = '{"datetime": "2024-01-15 10:30:00"}'
        entries5 = self.parser.parse(json5)
        assert entries5[0].timestamp == "2024-01-15 10:30:00"

        # source (sourceSystem的替代)
        json6 = '{"source": "HIS"}'
        entries6 = self.parser.parse(json6)
        assert entries6[0].source_system == "HIS"

        # sender
        json7 = '{"sender": "HIS"}'
        entries7 = self.parser.parse(json7)
        assert entries7[0].source_system == "HIS"

        # client
        json8 = '{"client": "HIS"}'
        entries8 = self.parser.parse(json8)
        assert entries8[0].source_system == "HIS"

        # target (targetSystem的替代)
        json9 = '{"target": "LIS"}'
        entries9 = self.parser.parse(json9)
        assert entries9[0].target_system == "LIS"

        # receiver
        json10 = '{"receiver": "LIS"}'
        entries10 = self.parser.parse(json10)
        assert entries10[0].target_system == "LIS"

        # server
        json11 = '{"server": "LIS"}'
        entries11 = self.parser.parse(json11)
        assert entries11[0].target_system == "LIS"

        # code (errorCode的替代)
        json12 = '{"code": "E001"}'
        entries12 = self.parser.parse(json12)
        assert entries12[0].error_code == "E001"

        # errCode
        json13 = '{"errCode": "E002"}'
        entries13 = self.parser.parse(json13)
        assert entries13[0].error_code == "E002"

        # statusCode
        json14 = '{"statusCode": "E003"}'
        entries14 = self.parser.parse(json14)
        assert entries14[0].error_code == "E003"

        # msg (errorMessage的替代)
        json15 = '{"msg": "Error message via msg"}'
        entries15 = self.parser.parse(json15)
        assert entries15[0].error_message == "Error message via msg"

        # errMsg
        json16 = '{"errMsg": "Error message via errMsg"}'
        entries16 = self.parser.parse(json16)
        assert entries16[0].error_message == "Error message via errMsg"

        # description
        json17 = '{"description": "Error via description"}'
        entries17 = self.parser.parse(json17)
        assert entries17[0].error_message == "Error via description"

    # ===== 日期时间格式标准化测试 =====

    def test_datetime_standardization(self):
        """测试各种日期时间格式的标准化"""
        # 标准格式 (YYYY-MM-DD HH:mm:ss)
        json1 = '{"timestamp": "2024-01-15 10:30:00"}'
        entries1 = self.parser.parse(json1)
        assert entries1[0].standardized_timestamp == "2024-01-15 10:30:00"

        # ISO 8601 格式
        json2 = '{"timestamp": "2024-01-15T10:30:00"}'
        entries2 = self.parser.parse(json2)
        assert entries2[0].standardized_timestamp == "2024-01-15 10:30:00"

        # ISO 8601 带毫秒
        json3 = '{"timestamp": "2024-01-15T10:30:00.123"}'
        entries3 = self.parser.parse(json3)
        assert entries3[0].standardized_timestamp == "2024-01-15 10:30:00"

        # 斜杠日期格式
        json4 = '{"timestamp": "2024/01/15 10:30:00"}'
        entries4 = self.parser.parse(json4)
        assert entries4[0].standardized_timestamp == "2024-01-15 10:30:00"

        # 点号日期格式
        json5 = '{"timestamp": "2024.01.15 10:30:00"}'
        entries5 = self.parser.parse(json5)
        assert entries5[0].standardized_timestamp == "2024-01-15 10:30:00"

        # 中文日期格式
        json6 = '{"timestamp": "2024年01月15日 10:30:00"}'
        entries6 = self.parser.parse(json6)
        assert entries6[0].standardized_timestamp == "2024-01-15 10:30:00"

        # 仅日期
        json7 = '{"timestamp": "2024-01-15"}'
        entries7 = self.parser.parse(json7)
        assert entries7[0].standardized_timestamp == "2024-01-15"

    def test_unix_timestamp(self):
        """测试Unix时间戳解析"""
        # Unix秒时间戳
        json1 = '{"timestamp": "1705315800"}'
        entries1 = self.parser.parse(json1)
        # 2024-01-15 10:50:00 UTC = 1705315800
        assert entries1[0].standardized_timestamp == "2024-01-15 10:50:00"

        # Unix毫秒时间戳
        json2 = '{"timestamp": "1705315800000"}'
        entries2 = self.parser.parse(json2)
        assert entries2[0].standardized_timestamp == "2024-01-15 10:50:00"

    # ===== 嵌套结构测试 =====

    def test_parse_nested_error(self):
        """测试嵌套错误对象解析"""
        json_str = '''{
            "error": {
                "code": "E001",
                "message": "Nested error message"
            }
        }'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        assert entries[0].error_message == "Nested error message"

    def test_parse_nested_detail(self):
        """测试嵌套detail对象解析"""
        json_str = '''{
            "detail": {
                "errorMessage": "Detail error message"
            }
        }'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        assert entries[0].error_message == "Detail error message"

    def test_parse_nested_data(self):
        """测试嵌套data对象解析"""
        json_str = '''{
            "data": {
                "description": "Data error description"
            }
        }'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        assert entries[0].error_message == "Data error description"

    def test_parse_deep_nested(self):
        """测试深度嵌套结构"""
        json_str = '''{
            "rootCause": {
                "detail": {
                    "error": "Deep nested error"
                }
            }
        }'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        assert entries[0].error_message == "Deep nested error"

    # ===== 提取级别和logger =====

    def test_parse_level(self):
        """测试日志级别提取"""
        json1 = '{"level": "ERROR"}'
        entries1 = self.parser.parse(json1)
        assert entries1[0].level == "ERROR"

        json2 = '{"Level": "WARN"}'
        entries2 = self.parser.parse(json2)
        assert entries2[0].level == "WARN"

        json3 = '{"severity": "INFO"}'
        entries3 = self.parser.parse(json3)
        assert entries3[0].level == "INFO"

        json4 = '{"priority": "HIGH"}'
        entries4 = self.parser.parse(json4)
        assert entries4[0].level == "HIGH"

    def test_parse_logger(self):
        """测试logger提取"""
        json1 = '{"logger": "com.his.service"}'
        entries1 = self.parser.parse(json1)
        assert entries1[0].logger == "com.his.service"

        json2 = '{"loggerName": "com.his.controller"}'
        entries2 = self.parser.parse(json2)
        assert entries2[0].logger == "com.his.controller"

        json3 = '{"category": "HIS"}'
        entries3 = self.parser.parse(json3)
        assert entries3[0].logger == "HIS"

    # ===== to_dict测试 =====

    def test_to_dict(self):
        """测试to_dict方法"""
        json_str = '{"timestamp": "2024-01-15 10:30:00", "sourceSystem": "HIS", "errorCode": "E001", "errorMessage": "Test error"}'

        entries = self.parser.parse(json_str)
        d = entries[0].to_dict()

        assert d['timestamp'] == "2024-01-15 10:30:00"
        assert d['standardized_timestamp'] == "2024-01-15 10:30:00"
        assert d['source_system'] == "HIS"
        assert d['error_code'] == "E001"
        assert d['error_message'] == "Test error"

    # ===== 边界情况测试 =====

    def test_parse_empty_content(self):
        """测试空内容解析"""
        entries = self.parser.parse("")
        assert len(entries) == 0

    def test_parse_whitespace_only(self):
        """测试仅空白字符解析"""
        entries = self.parser.parse("   \n\t  ")
        assert len(entries) == 0

    def test_parse_invalid_json(self):
        """测试无效JSON解析"""
        entries = self.parser.parse("not a valid json")
        assert len(entries) == 0

    def test_parse_json_with_extra_fields(self):
        """测试带额外字段的JSON解析"""
        json_str = '''{
            "timestamp": "2024-01-15 10:30:00",
            "sourceSystem": "HIS",
            "targetSystem": "LIS",
            "errorCode": "E001",
            "errorMessage": "Test error",
            "extraField1": "value1",
            "extraField2": "value2"
        }'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        assert entries[0].timestamp == "2024-01-15 10:30:00"
        assert entries[0].source_system == "HIS"
        assert entries[0].error_code == "E001"

    def test_parse_mixed_json_lines_with_empty_lines(self):
        """测试混合JSON Lines带空行"""
        json_str = '''{"timestamp": "2024-01-15 10:30:00", "errorCode": "E001"}

{"timestamp": "2024-01-15 10:31:00", "errorCode": "E002"}

{"timestamp": "2024-01-15 10:32:00", "errorCode": "E003"}'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 3
        assert entries[0].error_code == "E001"
        assert entries[1].error_code == "E002"
        assert entries[2].error_code == "E003"

    def test_parse_null_field_values(self):
        """测试null字段值"""
        json_str = '{"timestamp": null, "errorMessage": "Test"}'

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        assert entries[0].timestamp is None
        assert entries[0].error_message == "Test"

    def test_parse_numeric_error_code(self):
        """测试数值类型错误代码"""
        json_str = '{"errorCode": 500}'

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        assert entries[0].error_code == "500"

    # ===== HIS接口常见错误场景测试 =====

    def test_his_interface_timeout_error(self):
        """测试HIS接口超时错误场景"""
        json_str = '''{
            "timestamp": "2024-01-15T10:30:00",
            "sourceSystem": "HIS",
            "targetSystem": "EMR",
            "errorCode": "TIMEOUT",
            "errorMessage": "Connection timeout after 30000ms",
            "level": "ERROR"
        }'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        e = entries[0]
        assert e.source_system == "HIS"
        assert e.target_system == "EMR"
        assert e.error_code == "TIMEOUT"
        assert e.error_message == "Connection timeout after 30000ms"
        assert e.level == "ERROR"
        assert e.standardized_timestamp == "2024-01-15 10:30:00"

    def test_his_interface_connection_refused(self):
        """测试HIS接口连接拒绝场景"""
        json_str = '''{
            "timestamp": "2024-01-15 10:31:00",
            "source": "LIS",
            "target": "HIS",
            "code": "CONN_REFUSED",
            "message": "Connection refused:目标系统不可达",
            "logger": "com.his.connector"
        }'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        e = entries[0]
        assert e.source_system == "LIS"
        assert e.target_system == "HIS"
        assert e.error_code == "CONN_REFUSED"
        assert "Connection refused" in e.error_message
        assert e.logger == "com.his.connector"

    def test_his_interface_auth_failure(self):
        """测试HIS接口认证失败场景"""
        json_str = '''{
            "@timestamp": "2024-01-15T10:32:00.000Z",
            "sender": "PACS",
            "receiver": "HIS",
            "statusCode": "AUTH_FAIL",
            "description": "Authentication failed: invalid token"
        }'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        e = entries[0]
        assert e.source_system == "PACS"
        assert e.target_system == "HIS"
        assert e.error_code == "AUTH_FAIL"
        assert "Authentication failed" in e.error_message

    def test_his_interface_field_missing(self):
        """测试HIS接口字段缺失场景"""
        json_str = '''{
            "logTime": "2024-01-15T10:33:00",
            "client": "RIS",
            "server": "HIS",
            "errCode": "FIELD_MISSING",
            "error": "Required field 'patientId' is missing"
        }'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 1
        e = entries[0]
        assert e.source_system == "RIS"
        assert e.target_system == "HIS"
        assert e.error_code == "FIELD_MISSING"
        assert "patientId" in e.error_message

    def test_his_interface_batch_query_error(self):
        """测试HIS批量查询错误场景"""
        json_str = '''[
            {"createTime": "2024-01-15 10:30:00", "code": "E001", "msg": "Query error 1"},
            {"createTime": "2024-01-15 10:31:00", "code": "E002", "msg": "Query error 2"},
            {"createTime": "2024-01-15 10:32:00", "code": "E003", "msg": "Query error 3"}
        ]'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 3
        assert all(e.error_message.startswith("Query error") for e in entries)
        assert entries[0].error_code == "E001"
        assert entries[2].error_code == "E003"

    def test_his_interface_json_lines_logs(self):
        """测试HIS JSON Lines日志格式"""
        json_str = '''{"datetime":"2024-01-15T10:30:00","from":"HIS","to":"LIS","errorCode":"1001","msg":"Interface error"}
{"datetime":"2024-01-15T10:31:00","from":"LIS","to":"HIS","errorCode":"1002","msg":"Response timeout"}
{"datetime":"2024-01-15T10:32:00","from":"HIS","to":"PACS","errorCode":"1003","msg":"Data format error"}'''

        entries = self.parser.parse(json_str)
        assert len(entries) == 3
        assert entries[0].source_system == "HIS"
        assert entries[0].target_system == "LIS"
        assert entries[1].source_system == "LIS"
        assert entries[1].target_system == "HIS"
        assert entries[2].error_code == "1003"
        # 验证日期时间标准化
        assert entries[0].standardized_timestamp == "2024-01-15 10:30:00"
        assert entries[1].standardized_timestamp == "2024-01-15 10:31:00"
        assert entries[2].standardized_timestamp == "2024-01-15 10:32:00"