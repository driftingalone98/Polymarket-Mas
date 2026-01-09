"""
Crawler 基础工具

定义文档数据结构、抽象的抓取器接口以及统一的管理器。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from loguru import logger


@dataclass
class Document:
    """
    统一的文档数据模型，供 Agent 或其他模块消费。
    """

    title: str
    content: str
    source: str
    url: Optional[str] = None
    timestamp: Optional[datetime] = None
    score: Optional[float] = None
    doc_type: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class DocumentFetcher(ABC):
    """
    文档抓取器抽象类，所有外部数据源实现需继承此类。
    """

    name: str

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def fetch(self, query: str, **kwargs) -> List[Document]:
        """
        执行抓取逻辑并返回统一的 Document 列表。
        """


class CrawlerManager:
    """
    简单的抓取器管理器，提供注册和分发能力。
    """

    def __init__(self):
        self._fetchers: Dict[str, DocumentFetcher] = {}

    def register(self, fetcher: DocumentFetcher) -> None:
        """
        注册一个抓取器，后注册的抓取器会覆盖同名实例。
        """
        logger.debug(f"注册抓取器: {fetcher.name}")
        self._fetchers[fetcher.name] = fetcher

    def get_fetcher(self, name: str) -> Optional[DocumentFetcher]:
        """
        返回指定名称的抓取器。
        """
        return self._fetchers.get(name)

    def fetch(self, name: str, query: str, **kwargs) -> List[Document]:
        """
        调用特定抓取器执行抓取。
        """
        fetcher = self.get_fetcher(name)
        if not fetcher:
            raise KeyError(f"未找到抓取器: {name}")
        logger.info(f"[Crawler] {name} <- {query}")
        return fetcher.fetch(query, **kwargs)

    def fetch_all(self, query: str, **kwargs) -> Dict[str, List[Document]]:
        """
        调用所有已注册抓取器，返回以抓取器名为键的结果字典。
        """
        aggregated: Dict[str, List[Document]] = {}
        for name, fetcher in self._fetchers.items():
            logger.info(f"[Crawler] {name} <- {query}")
            aggregated[name] = fetcher.fetch(query, **kwargs)
        return aggregated

    @property
    def available_sources(self) -> List[str]:
        """
        返回当前已注册的抓取器名称。
        """
        return sorted(self._fetchers.keys())

