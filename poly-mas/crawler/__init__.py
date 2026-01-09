"""
Crawler package

提供统一的文档抓取接口，集成 Mastodon 与 Tavily 等数据源。
"""

from .base import Document, DocumentFetcher, CrawlerManager
from .mastodon_fetcher import MastodonDocumentFetcher
from .tavily_fetcher import TavilyDocumentFetcher
from .ai import AIQueryOptimizer
from .service import CrawlerService, CrawlResult
from .storage import CrawlerStorage

__all__ = [
    "Document",
    "DocumentFetcher",
    "CrawlerManager",
    "MastodonDocumentFetcher",
    "TavilyDocumentFetcher",
    "AIQueryOptimizer",
    "CrawlerService",
    "CrawlResult",
    "CrawlerStorage",
]

