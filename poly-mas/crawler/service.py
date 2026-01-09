"""
Crawler 主服务：结合 AI 查询优化与多数据源抓取。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from loguru import logger

from .ai import AIQueryOptimizer
from .base import CrawlerManager, Document
from .mastodon_fetcher import MastodonDocumentFetcher
from .storage import CrawlerStorage


@dataclass
class CrawlResult:
    optimized_queries: List[str]
    documents: Dict[str, List[Document]] = field(default_factory=dict)


class CrawlerService:
    """
    统一入口：先通过 AI 优化查询，再使用注册的抓取器获取帖子。
    """

    def __init__(self) -> None:
        self.optimizer = AIQueryOptimizer()
        self.manager = CrawlerManager()
        self.storage = CrawlerStorage()
        self._register_default_fetchers()

    def _register_default_fetchers(self) -> None:
        for fetcher_cls in (MastodonDocumentFetcher):
            try:
                fetcher = fetcher_cls()
                self.manager.register(fetcher)
            except Exception as exc:
                logger.warning(f"初始化 {fetcher_cls.__name__} 失败，已跳过: {exc}")

    def crawl(
        self,
        query: str,
        sources: Optional[List[str]] = None,
        include_original: bool = True,
        per_source_kwargs: Optional[Dict[str, Dict]] = None,
    ) -> CrawlResult:
        """
        根据原始查询进行抓取。

        Args:
            query: 原始检索词
            sources: 指定需要使用的抓取器，默认为全部
            include_original: 是否包含原始 query
            per_source_kwargs: 指定每个抓取器的额外参数
        """
        optimized_queries = self.optimizer.optimize(query, count=3)
        if include_original:
            optimized_queries = [query] + optimized_queries

        active_sources = sources or self.manager.available_sources
        documents: Dict[str, List[Document]] = {}
        for q in optimized_queries:
            print(f"Crawling query: {q}")
            for source in active_sources:
                kwargs = (per_source_kwargs or {}).get(source, {})
                key = f"{source}:{q}"
                try:
                    posts = self.manager.fetch(source, q, **kwargs)
                    documents[key] = posts
                    self.storage.save_documents(posts)
                except Exception as exc:
                    logger.error(f"[Crawler] {source} 抓取 '{q}' 失败: {exc}")
                    documents[key] = []

        return CrawlResult(optimized_queries=optimized_queries, documents=documents)

if __name__ == "__main__":
    crawler = CrawlerService()
    result = crawler.crawl(query="Honduras Presidential Election")
    print(result)