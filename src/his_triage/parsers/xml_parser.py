"""
XML格式接口日志解析器

提取错误节点、时间戳、源目标系统、错误描述等关键字段。
"""

from dataclasses import dataclass
from typing import Optional, List
import re
import xml.etree.ElementTree as ET


@dataclass
class XmlLogEntry:
    """XML日志条目"""
    timestamp: Optional[str] = None
    source_system: Optional[str] = None
    target_system: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    raw_xml: str = ""


class XmlLogParser:
    """
    XML格式日志解析器
    """

    # 常见的XML命名空间
    NAMESPACES = {
        'ns0': 'http://tempuri.org/',
        'ns1': 'http://schemas.xmlsoap.org/',
        'soap': 'http://schemas.xmlsoap.org/soap/envelope/',
    }

    def __init__(self):
        # 只注册非冲突的命名空间
        pass  # 简化处理，避免注册冲突

    def parse(self, content: str) -> List[XmlLogEntry]:
        """
        解析XML格式日志。

        Args:
            content: XML内容字符串

        Returns:
            XmlLogEntry列表
        """
        entries = []

        # 尝试解析整个XML文档
        try:
            root = ET.fromstring(content)
            entry = self._parse_element(root, content)
            if entry:
                entries.append(entry)
        except ET.ParseError:
            # 如果是多个XML块，尝试逐个解析
            blocks = self._split_xml_blocks(content)
            for block in blocks:
                try:
                    root = ET.fromstring(block)
                    entry = self._parse_element(root, block)
                    if entry:
                        entries.append(entry)
                except ET.ParseError:
                    continue

        return entries

    def _split_xml_blocks(self, content: str) -> List[str]:
        """分割多个XML块"""
        blocks = []
        # 简单分割：寻找 <?xml 开头
        pattern = r'(<\?xml[^?]*\?>)'
        parts = re.split(pattern, content)
        current = ""
        for part in parts:
            if part.startswith('<?xml'):
                if current.strip():
                    blocks.append(current.strip())
                current = part
            else:
                current += part
        if current.strip():
            blocks.append(current.strip())
        return blocks

    def _parse_element(self, elem: ET.Element, content: str = "") -> Optional[XmlLogEntry]:
        """解析XML元素"""
        entry = XmlLogEntry()

        # 获取原始XML（保留完整原始内容用于LLM分析）
        entry.raw_xml = content if content else ET.tostring(elem, encoding='unicode')

        # 尝试提取各字段（不使用命名空间前缀搜索，支持带命名空间前缀的元素）
        # 时间戳
        for tag, ns in [('timestamp', None), ('TimeStamp', None), ('CreateTime', None), ('logTime', None),
                        ('ns0:timestamp', 'ns0'), ('ns1:timestamp', 'ns1')]:
            found = self._find_element(elem, tag, ns)
            if found is not None and found.text:
                entry.timestamp = found.text
                break

        # 源系统
        for tag, ns in [('sourceSystem', None), ('SourceSystem', None), ('From', None), ('Sender', None),
                        ('ns0:sourceSystem', 'ns0'), ('ns1:sourceSystem', 'ns1')]:
            found = self._find_element(elem, tag, ns)
            if found is not None and found.text:
                entry.source_system = found.text
                break

        # 目标系统
        for tag, ns in [('targetSystem', None), ('TargetSystem', None), ('To', None), ('Receiver', None),
                        ('ns0:targetSystem', 'ns0'), ('ns1:targetSystem', 'ns1')]:
            found = self._find_element(elem, tag, ns)
            if found is not None and found.text:
                entry.target_system = found.text
                break

        # 错误代码
        for tag, ns in [('errorCode', None), ('ErrorCode', None), ('Code', None), ('faultCode', None),
                        ('ns0:errorCode', 'ns0'), ('ns1:errorCode', 'ns1')]:
            found = self._find_element(elem, tag, ns)
            if found is not None and found.text:
                entry.error_code = found.text
                break

        # 错误消息
        for tag, ns in [('errorMessage', None), ('ErrorMessage', None), ('Message', None), ('faultString', None), ('Description', None),
                        ('ns0:errorMessage', 'ns0'), ('ns1:errorMessage', 'ns1')]:
            found = self._find_element(elem, tag, ns)
            if found is not None and found.text:
                entry.error_message = found.text
                break

        return entry

    def _find_element(self, elem: ET.Element, tag: str, ns: str = None) -> Optional[ET.Element]:
        """查找元素，支持带命名空间前缀的标签名"""
        # 如果标签包含命名空间前缀，先提取URI再查找
        if ':' in tag:
            try:
                prefix = tag.split(':')[0]
                uri = self._extract_namespace_uri(elem, prefix)
                if uri:
                    # 使用命名空间 URI 进行查找
                    local_name = tag.split(':')[1]
                    found = elem.find(f".//{{{uri}}}{local_name}")
                    return found
            except Exception:
                pass
        else:
            # 普通标签直接查找
            found = elem.find(f".//{tag}")
            return found

        return None

    def _extract_namespace_uri(self, elem: ET.Element, prefix: str) -> Optional[str]:
        """从元素中提取指定前缀的命名空间URI"""
        xml_str = ET.tostring(elem, encoding='unicode')

        # 匹配 xmlns:prefix="uri" 格式
        pattern = rf'xmlns:{prefix}="([^"]+)"'
        match = re.search(pattern, xml_str)
        if match:
            return match.group(1)

        # 匹配 xmlns="uri" 格式（默认命名空间）
        if prefix == 'ns0':
            pattern = r'xmlns="([^"]+)"'
            match = re.search(pattern, xml_str)
            if match:
                return match.group(1)

        return None
