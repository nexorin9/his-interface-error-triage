"""
XML日志解析器单元测试

测试XmlLogParser对各种XML格式日志的解析能力。
"""

import sys
sys.path.insert(0, 'src')

import pytest
from his_triage.parsers.xml_parser import XmlLogParser, XmlLogEntry


class TestXmlLogParser:
    """XmlLogParser测试类"""

    def setup_method(self):
        """每个测试方法前创建新的解析器实例"""
        self.parser = XmlLogParser()

    # ===== 基本解析测试 =====

    def test_parse_simple_xml(self):
        """测试简单XML解析"""
        xml = '''<?xml version="1.0" encoding="UTF-8"?>
<LogEntry>
    <timestamp>2024-01-15 10:30:00</timestamp>
    <sourceSystem>HIS</sourceSystem>
    <targetSystem>LIS</targetSystem>
    <errorCode>1001</errorCode>
    <errorMessage>Connection timeout</errorMessage>
</LogEntry>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        e = entries[0]
        assert e.timestamp == "2024-01-15 10:30:00"
        assert e.source_system == "HIS"
        assert e.target_system == "LIS"
        assert e.error_code == "1001"
        assert e.error_message == "Connection timeout"
        assert e.raw_xml != ""

    def test_parse_without_xml_declaration(self):
        """测试不带XML声明的解析"""
        xml = '''<LogEntry>
    <errorCode>500</errorCode>
    <errorMessage>Internal server error</errorMessage>
</LogEntry>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        assert entries[0].error_code == "500"
        assert entries[0].error_message == "Internal server error"

    # ===== 字段变体名称测试 =====

    def test_parse_alternative_field_names(self):
        """测试不同字段名称变体"""
        # TimeStamp (大写S)
        xml1 = '<LogEntry><TimeStamp>2024-01-15</TimeStamp></LogEntry>'
        entries1 = self.parser.parse(xml1)
        assert entries1[0].timestamp == "2024-01-15"

        # CreateTime
        xml2 = '<LogEntry><CreateTime>2024-01-15</CreateTime></LogEntry>'
        entries2 = self.parser.parse(xml2)
        assert entries2[0].timestamp == "2024-01-15"

        # logTime (小写)
        xml3 = '<LogEntry><logTime>2024-01-15</logTime></LogEntry>'
        entries3 = self.parser.parse(xml3)
        assert entries3[0].timestamp == "2024-01-15"

        # Code (ErrorCode的替代)
        xml4 = '<LogEntry><Code>E001</Code></LogEntry>'
        entries4 = self.parser.parse(xml4)
        assert entries4[0].error_code == "E001"

        # faultCode (SOAP风格)
        xml5 = '<LogEntry><faultCode>1001</faultCode></LogEntry>'
        entries5 = self.parser.parse(xml5)
        assert entries5[0].error_code == "1001"

        # Message (errorMessage的替代)
        xml6 = '<LogEntry><Message>Test message</Message></LogEntry>'
        entries6 = self.parser.parse(xml6)
        assert entries6[0].error_message == "Test message"

        # faultString (SOAP风格)
        xml7 = '<LogEntry><faultString>SOAP fault</faultString></LogEntry>'
        entries7 = self.parser.parse(xml7)
        assert entries7[0].error_message == "SOAP fault"

        # Description
        xml8 = '<LogEntry><Description>Some description</Description></LogEntry>'
        entries8 = self.parser.parse(xml8)
        assert entries8[0].error_message == "Some description"

    # ===== 命名空间测试 =====

    def test_parse_ns0_namespace(self):
        """测试ns0命名空间前缀"""
        xml = '''<ns0:LogEntry xmlns:ns0="http://tempuri.org/">
    <ns0:timestamp>2024-01-15</ns0:timestamp>
    <ns0:sourceSystem>HIS</ns0:sourceSystem>
    <ns0:targetSystem>LIS</ns0:targetSystem>
    <ns0:errorCode>500</ns0:errorCode>
    <ns0:errorMessage>Error message</ns0:errorMessage>
</ns0:LogEntry>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        e = entries[0]
        assert e.timestamp == "2024-01-15"
        assert e.source_system == "HIS"
        assert e.target_system == "LIS"
        assert e.error_code == "500"
        assert e.error_message == "Error message"

    def test_parse_ns1_namespace(self):
        """测试ns1命名空间前缀"""
        xml = '''<ns1:LogEntry xmlns:ns1="http://schemas.xmlsoap.org/">
    <ns1:errorCode>1001</ns1:errorCode>
    <ns1:errorMessage>Timeout</ns1:errorMessage>
</ns1:LogEntry>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        assert entries[0].error_code == "1001"
        assert entries[0].error_message == "Timeout"

    def test_parse_default_namespace(self):
        """测试默认命名空间（映射到ns0）"""
        xml = '''<LogEntry xmlns="http://tempuri.org/">
    <timestamp>2024-01-15</timestamp>
    <errorCode>200</errorCode>
</LogEntry>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        assert entries[0].timestamp == "2024-01-15"
        assert entries[0].error_code == "200"

    def test_parse_soap_envelope(self):
        """测试SOAP Envelope格式"""
        xml = '''<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
<soap:Body>
<Fault>
<faultCode>1001</faultCode>
<faultString>Server error</faultString>
</Fault>
</soap:Body>
</soap:Envelope>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        assert entries[0].error_code == "1001"
        assert entries[0].error_message == "Server error"

    # ===== CDATA测试 =====

    def test_parse_cdata_content(self):
        """测试CDATA节处理"""
        xml = '''<LogEntry>
    <errorMessage><![CDATA[<html>Special & "chars"</html>]]></errorMessage>
</LogEntry>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        assert "<html>Special & \"chars\"</html>" == entries[0].error_message

    def test_parse_cdata_preserves_content(self):
        """测试CDATA内容原样保留"""
        xml = '''<LogEntry>
    <rawData><![CDATA[{"key": "value", "nested": {"a": 1}}]]></rawData>
</LogEntry>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        # rawData不被识别为标准字段，所以errorMessage为None
        assert entries[0].error_message is None

    # ===== 多个XML块测试 =====

    def test_parse_multiple_xml_blocks(self):
        """测试解析多个XML块（无公共外层）"""
        xml = '''<?xml version="1.0"?>
<LogEntry><errorCode>1001</errorCode></LogEntry>
<?xml version="1.0"?>
<LogEntry><errorCode>1002</errorCode></LogEntry>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 2
        assert entries[0].error_code == "1001"
        assert entries[1].error_code == "1002"

    # ===== 嵌套结构测试 =====

    def test_parse_nested_structure(self):
        """测试嵌套XML结构"""
        xml = '''<Root>
    <LogEntry>
        <Header>
            <timestamp>2024-01-15</timestamp>
        </Header>
        <Body>
            <errorCode>500</errorCode>
            <errorMessage>Server error</errorMessage>
        </Body>
    </LogEntry>
</Root>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        assert entries[0].timestamp == "2024-01-15"
        assert entries[0].error_code == "500"
        assert entries[0].error_message == "Server error"

    def test_parse_deeply_nested(self):
        """测试深层嵌套"""
        xml = '''<Root>
    <Level1>
        <Level2>
            <Level3>
                <timestamp>2024-01-15 10:30:00</timestamp>
                <errorMessage>Deep nested error</errorMessage>
            </Level3>
        </Level2>
    </Level1>
</Root>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        assert entries[0].timestamp == "2024-01-15 10:30:00"
        assert entries[0].error_message == "Deep nested error"

    # ===== 边界情况测试 =====

    def test_parse_empty_xml(self):
        """测试空XML"""
        xml = ''
        entries = self.parser.parse(xml)
        assert len(entries) == 0

    def test_parse_invalid_xml(self):
        """测试无效XML"""
        xml = '<LogEntry><errorCode>test'
        entries = self.parser.parse(xml)
        # 无效XML应返回空列表
        assert len(entries) == 0

    def test_parse_missing_fields(self):
        """测试缺失可选字段"""
        xml = '<LogEntry><timestamp>2024-01-15</timestamp></LogEntry>'

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        e = entries[0]
        assert e.timestamp == "2024-01-15"
        assert e.source_system is None
        assert e.target_system is None
        assert e.error_code is None
        assert e.error_message is None

    def test_parse_empty_field_values(self):
        """测试空字段值"""
        xml = '<LogEntry><timestamp></timestamp><errorCode/></LogEntry>'

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        # 空值不应被设置
        assert entries[0].timestamp is None
        assert entries[0].error_code is None

    def test_parse_whitespace_in_fields(self):
        """测试字段中的空白字符"""
        xml = '<LogEntry>\n    <timestamp>  2024-01-15  </timestamp>\n</LogEntry>'

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        # ElementTree会保留空白
        assert entries[0].timestamp is not None

    # ===== raw_xml测试 =====

    def test_raw_xml_preserved(self):
        """测试原始XML被保留"""
        xml = '<?xml version="1.0"?>\n<LogEntry><errorCode>1001</errorCode></LogEntry>'

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        # raw_xml应该包含原始内容
        assert 'errorCode' in entries[0].raw_xml
        assert '1001' in entries[0].raw_xml

    # ===== HIS接口常见错误场景 =====

    def test_parse_his_interface_timeout(self):
        """测试HIS接口超时错误"""
        xml = '''<?xml version="1.0" encoding="UTF-8"?>
<InterfaceLog>
    <timestamp>2024-03-30 10:15:32</timestamp>
    <sourceSystem>HIS</sourceSystem>
    <targetSystem>EMR</targetSystem>
    <errorCode>T001</errorCode>
    <errorMessage>Connection timeout after 30s</errorMessage>
</InterfaceLog>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        e = entries[0]
        assert e.timestamp == "2024-03-30 10:15:32"
        assert e.source_system == "HIS"
        assert e.target_system == "EMR"
        assert e.error_code == "T001"
        assert e.error_message == "Connection timeout after 30s"

    def test_parse_his_interface_auth_error(self):
        """测试HIS接口认证错误"""
        xml = '''<InterfaceError>
    <TimeStamp>2024-03-30T10:20:00</TimeStamp>
    <sourceSystem>LIS</sourceSystem>
    <targetSystem>HIS</targetSystem>
    <errorCode>A001</errorCode>
    <errorMessage>Authentication failed: invalid token</errorMessage>
</InterfaceError>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        e = entries[0]
        assert e.timestamp == "2024-03-30T10:20:00"
        assert e.error_code == "A001"
        assert "Authentication failed" in e.error_message

    def test_parse_soap_fault_response(self):
        """测试SOAP Fault响应"""
        xml = '''<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <soap:Fault>
      <faultCode>soap:Server</faultCode>
      <faultString>Internal server error</faultString>
    </soap:Fault>
  </soap:Body>
</soap:Envelope>'''

        entries = self.parser.parse(xml)
        assert len(entries) == 1
        assert entries[0].error_code == "soap:Server"
        assert entries[0].error_message == "Internal server error"


class TestXmlLogEntry:
    """XmlLogEntry数据类测试"""

    def test_default_values(self):
        """测试默认值"""
        entry = XmlLogEntry()
        assert entry.timestamp is None
        assert entry.source_system is None
        assert entry.target_system is None
        assert entry.error_code is None
        assert entry.error_message is None
        assert entry.raw_xml == ""

    def test_custom_values(self):
        """测试自定义值"""
        entry = XmlLogEntry(
            timestamp="2024-01-15",
            source_system="HIS",
            target_system="LIS",
            error_code="500",
            error_message="Error",
            raw_xml="<LogEntry/>"
        )
        assert entry.timestamp == "2024-01-15"
        assert entry.source_system == "HIS"
        assert entry.target_system == "LIS"
        assert entry.error_code == "500"
        assert entry.error_message == "Error"
        assert entry.raw_xml == "<LogEntry/>"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])