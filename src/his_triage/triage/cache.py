"""
归因结果缓存模块

避免对相同错误重复调用LLM。
"""

import hashlib
from typing import Optional, Dict, Any
import json


class TriageCache:
    """
    归因结果缓存

    使用日志内容的hash作为key，缓存归因结果。
    """

    def __init__(self, max_size: int = 1000):
        """
        初始化缓存。

        Args:
            max_size: 最大缓存条目数
        """
        self._cache: Dict[str, Any] = {}
        self._max_size = max_size

    def get(self, log_content: str) -> Optional[Any]:
        """
        获取缓存的归因结果。

        Args:
            log_content: 日志内容

        Returns:
            缓存的归因结果，如果未命中则返回None
        """
        key = self._make_key(log_content)
        return self._cache.get(key)

    def set(self, log_content: str, result: Any):
        """
        缓存归因结果。

        Args:
            log_content: 日志内容
            result: 归因结果
        """
        if len(self._cache) >= self._max_size:
            # 简单策略：清空一半
            keys = list(self._cache.keys())
            for key in keys[:self._max_size // 2]:
                del self._cache[key]

        key = self._make_key(log_content)
        self._cache[key] = result

    def clear(self):
        """清空缓存"""
        self._cache.clear()

    def _make_key(self, content: str) -> str:
        """生成缓存key"""
        return hashlib.md5(content.encode('utf-8')).hexdigest()

    def __len__(self) -> int:
        return len(self._cache)
