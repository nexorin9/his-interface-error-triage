"""
JSON格式接口日志解析器

处理常见的 HIS 日志 JSON 结构（单条JSON或JSON Lines格式）。
"""

from dataclasses import dataclass, field
from typing import Optional, List, Any, Dict
import json
import re
from datetime import datetime, timezone


@dataclass
class JsonLogEntry:
    """JSON日志条目"""
    timestamp: Optional[str] = None
    standardized_timestamp: Optional[str] = None  # 标准化后的时间戳 (YYYY-MM-DD HH:mm:ss)
    source_system: Optional[str] = None
    target_system: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    level: Optional[str] = None
    logger: Optional[str] = None
    raw_json: str = ""

    def to_dict(self) -> dict:
        return {
            'timestamp': self.timestamp,
            'standardized_timestamp': self.standardized_timestamp,
            'source_system': self.source_system,
            'target_system': self.target_system,
            'error_code': self.error_code,
            'error_message': self.error_message,
            'level': self.level,
            'logger': self.logger,
        }


class JsonLogParser:
    """
    JSON格式日志解析器
    """

    # 常见的字段映射
    TIMESTAMP_FIELDS = ['timestamp', 'time', '@timestamp', 'logTime', 'createTime', 'datetime']
    SOURCE_FIELDS = ['source', 'sourceSystem', 'sender', 'from', 'client']
    TARGET_FIELDS = ['target', 'targetSystem', 'receiver', 'to', 'server']
    ERROR_CODE_FIELDS = ['errorCode', 'code', 'errCode', 'statusCode']
    ERROR_MESSAGE_FIELDS = ['errorMessage', 'message', 'msg', 'errMsg', 'description']

    def parse(self, content: str) -> List[JsonLogEntry]:
        """
        解析JSON格式日志。

        Args:
            content: JSON内容字符串

        Returns:
            JsonLogEntry列表
        """
        entries = []
        content = content.strip()

        # 尝试解析为单条JSON对象
        try:
            obj = json.loads(content)
            if isinstance(obj, dict):
                entry = self._parse_object(obj)
                entry.raw_json = json.dumps(obj, ensure_ascii=False)
                entries.append(entry)
                return entries
        except json.JSONDecodeError:
            pass

        # 尝试解析为JSON数组
        try:
            arr = json.loads(content)
            if isinstance(arr, list):
                for item in arr:
                    if isinstance(item, dict):
                        entry = self._parse_object(item)
                        entry.raw_json = json.dumps(item, ensure_ascii=False)
                        entries.append(entry)
                if entries:
                    return entries
        except json.JSONDecodeError:
            pass

        # 尝试解析为JSON Lines格式
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    entry = self._parse_object(obj)
                    entry.raw_json = line
                    entries.append(entry)
            except json.JSONDecodeError:
                continue

        return entries

    def _parse_object(self, obj: Dict[str, Any]) -> JsonLogEntry:
        """解析单个JSON对象"""
        entry = JsonLogEntry()

        # 提取时间戳
        raw_timestamp = self._find_field(obj, self.TIMESTAMP_FIELDS)
        entry.timestamp = raw_timestamp
        if raw_timestamp:
            entry.standardized_timestamp = self._standardize_datetime(raw_timestamp)

        # 提取源系统
        entry.source_system = self._find_field(obj, self.SOURCE_FIELDS)

        # 提取目标系统
        entry.target_system = self._find_field(obj, self.TARGET_FIELDS)

        # 提取错误代码
        entry.error_code = self._find_field(obj, self.ERROR_CODE_FIELDS)

        # 提取错误消息
        entry.error_message = self._find_field(obj, self.ERROR_MESSAGE_FIELDS)

        # 提取日志级别
        for level_field in ['level', 'Level', 'severity', 'priority']:
            if level_field in obj:
                entry.level = str(obj[level_field])
                break

        # 提取logger
        for logger_field in ['logger', 'loggerName', 'category']:
            if logger_field in obj:
                entry.logger = str(obj[logger_field])
                break

        # 递归查找嵌套的错误信息
        if not entry.error_message:
            entry.error_message = self._deep_find_error(obj)

        return entry

    def _find_field(self, obj: Dict[str, Any], fields: List[str]) -> Optional[str]:
        """在字典中查找字段"""
        for field in fields:
            if field in obj and obj[field]:
                return str(obj[field])
        return None

    def _deep_find_error(self, obj: Dict[str, Any], max_depth: int = 5) -> Optional[str]:
        """深度查找错误消息"""
        if max_depth <= 0:
            return None

        # 首先检查当前层的标准错误消息字段
        for field in ['errorMessage', 'message', 'msg', 'description']:
            if field in obj and obj[field]:
                return str(obj[field])

        # 检查嵌套的error对象（先检查dict，再检查string）
        if 'error' in obj:
            if isinstance(obj['error'], dict):
                for field in ['message', 'msg', 'description']:
                    if field in obj['error']:
                        return str(obj['error'][field])
            elif isinstance(obj['error'], str):
                return obj['error']

        # 递归检查子对象
        for key in ['detail', 'details', 'data', 'rootCause']:
            if key in obj and isinstance(obj[key], dict):
                result = self._deep_find_error(obj[key], max_depth - 1)
                if result:
                    return result

        return None

    # 日期时间格式标准化
    DATETIME_PATTERNS = [
        # ISO 8601 格式 (最宽松，放在最前面)
        (r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', '%Y-%m-%dT%H:%M:%S'),
        (r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+', '%Y-%m-%dT%H:%M:%S.%f'),
        (r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}', '%Y-%m-%dT%H:%M:%S%z'),
        # 标准日期时间格式
        (r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', '%Y-%m-%d %H:%M:%S'),
        (r'\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}', '%Y/%m/%d %H:%M:%S'),
        (r'\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}', '%Y.%m.%d %H:%M:%S'),
        # 中文常用格式
        (r'\d{4}年\d{2}月\d{2}日 \d{2}:\d{2}:\d{2}', '%Y年%m月%d日 %H:%M:%S'),
        # 日期优先格式
        (r'\d{4}-\d{2}-\d{2}', '%Y-%m-%d'),
        (r'\d{4}/\d{2}/\d{2}', '%Y/%m/%d'),
        (r'\d{4}\.\d{2}\.\d{2}', '%Y.%m.%d'),
        # 时间格式
        (r'\d{2}:\d{2}:\d{2}', '%H:%M:%S'),
        (r'\d{2}:\d{2}', '%H:%M'),
        # Unix 时间戳 (毫秒)
        (r'^\d{13}$', 'unix_ms'),
        # Unix 时间戳 (秒)
        (r'^\d{10}$', 'unix'),
    ]

    def _standardize_datetime(self, ts: str) -> Optional[str]:
        """将各种日期时间格式标准化为 YYYY-MM-DD HH:mm:ss 格式"""
        if not ts:
            return None

        ts = ts.strip()

        # 尝试 Unix 时间戳 (毫秒)
        if re.match(r'^\d{13}$', ts):
            try:
                dt = datetime.fromtimestamp(int(ts) / 1000, tz=timezone.utc)
                return dt.strftime('%Y-%m-%d %H:%M:%S')
            except (ValueError, OSError):
                pass

        # 尝试 Unix 时间戳 (秒)
        if re.match(r'^\d{10}$', ts):
            try:
                dt = datetime.fromtimestamp(int(ts), tz=timezone.utc)
                return dt.strftime('%Y-%m-%d %H:%M:%S')
            except (ValueError, OSError):
                pass

        # 日期时间格式映射 (pattern -> (input_format, has_time))
        datetime_formats = [
            # ISO 8601 格式
            ('%Y-%m-%dT%H:%M:%S', True),
            ('%Y-%m-%dT%H:%M:%S.%f', True),
            # 标准日期时间格式
            ('%Y-%m-%d %H:%M:%S', True),
            ('%Y/%m/%d %H:%M:%S', True),
            ('%Y.%m.%d %H:%M:%S', True),
            # 中文常用格式
            ('%Y年%m月%d日 %H:%M:%S', True),
            # 日期优先格式 (无时间部分)
            ('%Y-%m-%d', False),
            ('%Y/%m/%d', False),
            ('%Y.%m.%d', False),
            # 时间格式 (无日期部分)
            ('%H:%M:%S', None),  # None表示只有时间
            ('%H:%M', None),
        ]

        for fmt, has_time in datetime_formats:
            try:
                dt = datetime.strptime(ts, fmt)
                if has_time is True:
                    return dt.strftime('%Y-%m-%d %H:%M:%S')
                elif has_time is False:
                    return dt.strftime('%Y-%m-%d')
                else:
                    # 只有时间，返回时间部分
                    return dt.strftime('%H:%M:%S')
            except ValueError:
                continue

        # 如果以上都失败，返回原始值
        return ts
