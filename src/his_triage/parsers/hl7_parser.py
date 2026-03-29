"""
HL7 v2.x 消息解析器

提取 MSH（消息头）、ERR（错误段）、PID（患者信息）字段。
"""

from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime


@dataclass
class HL7Segment:
    """HL7段"""
    type: str
    fields: List[str]
    raw: str


@dataclass
class HL7Message:
    """HL7消息结构"""
    segments: List[HL7Segment]
    msh: Optional[dict] = None
    err: Optional[dict] = None
    pid: Optional[dict] = None
    raw: str = ""


class HL7Parser:
    """
    HL7 v2.x 消息解析器
    """

    SEGMENT_SEP = "\r"
    FIELD_SEP = "|"
    COMPONENT_SEP = "^"
    REPETITION_SEP = "~"
    SUBCOMPONENT_SEP = "&"

    def parse(self, text: str) -> HL7Message:
        """
        解析HL7消息文本。

        Args:
            text: HL7消息原始文本

        Returns:
            HL7Message 对象
        """
        segments = []
        msh_data = {}
        err_data = {}
        pid_data = {}

        lines = text.replace('\n', '\r').split('\r')
        for line in lines:
            line = line.strip()
            if not line:
                continue

            fields = line.split(self.FIELD_SEP)
            seg_type = fields[0] if fields else ""

            segment = HL7Segment(
                type=seg_type,
                fields=fields,
                raw=line
            )
            segments.append(segment)

            # 解析MSH段
            if seg_type == "MSH":
                msh_data = self._parse_msh(fields)
                msh_data['raw'] = line

            # 解析ERR段
            elif seg_type == "ERR":
                err_data = self._parse_err(fields)
                err_data['raw'] = line

            # 解析PID段
            elif seg_type == "PID":
                pid_data = self._parse_pid(fields)

        return HL7Message(
            segments=segments,
            msh=msh_data if msh_data else None,
            err=err_data if err_data else None,
            pid=pid_data if pid_data else None,
            raw=text
        )

    def _parse_msh(self, fields: List[str]) -> dict:
        """解析MSH段

        注意：MSH段的结构与其他段不同，MSH-1是字段分隔符（|），MSH-2是编码字符（^~\\&），
        所以实际的第一个字段MSH-3位于索引2。
        MSH-9（消息类型）是复合字段，包含消息码^触发事件^结构，这里返回完整值。
        """
        return {
            'source_system': self._get_component(fields, 2),
            'target_system': self._get_component(fields, 4),
            'timestamp': self._get_component(fields, 6),
            'message_type': fields[8] if len(fields) > 8 else '',  # MSH-9是复合字段，返回完整值
            'message_control_id': self._get_component(fields, 9),
            'processing_id': self._get_component(fields, 10),
            'version_id': self._get_component(fields, 11),
        }

    def _parse_err(self, fields: List[str]) -> dict:
        """解析ERR段

        ERR段结构：
        - ERR-3: 错误代码 (index 3)
        - ERR-4: 错误位置 (index 4)
        - ERR-7: 错误描述 (index 7，HL7 v2.x中ERR-5到ERR-7之间有多个字段)
        """
        return {
            'error_code': self._get_component(fields, 3),
            'error_location': self._get_component(fields, 4),
            'error_description': self._get_component(fields, 8),  # ERR-7实际在index 8
        }

    def _parse_pid(self, fields: List[str]) -> dict:
        """解析PID段"""
        return {
            'patient_id': self._get_component(fields, 3),
            'patient_identifier_list': self._get_component(fields, 4),
            'patient_name': self._get_component(fields, 5),
        }

    def _get_component(self, fields: List[str], index: int) -> str:
        """获取字段值，支持组件索引"""
        if index >= len(fields):
            return ""
        value = fields[index]
        # 取第一个组件
        if self.COMPONENT_SEP in value:
            return value.split(self.COMPONENT_SEP)[0]
        return value
