"""
Mastodon 文档抓取模块
"""

from __future__ import annotations

import html
import re
from datetime import datetime
from typing import List, Optional

from loguru import logger

try:
    from mastodon import Mastodon, MastodonError  # type: ignore
except ImportError as exc:  # pragma: no cover - 依赖缺失时提示
    raise ImportError(
        "未安装 mastodon.py 库，请运行 `pip install Mastodon.py`"
    ) from exc

from agents.config import settings

from .base import Document, DocumentFetcher


def _strip_html(content: str) -> str:
    """
    粗略移除 Mastodon 返回的 HTML 内容。
    """
    if not content:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", content)
    text = re.sub(r"</p>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def _parse_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        # Mastodon 返回 ISO8601，兼容 Z 结尾
        iso_value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(iso_value)
    except ValueError:
        return None


class MastodonDocumentFetcher(DocumentFetcher):
    """
    通过 Mastodon API 搜索公开动态并转换为 Document。
    """

    def __init__(
        self,
        access_token: Optional[str] = None,
        api_base_url: Optional[str] = None,
        default_limit: int = 20,
    ):
        super().__init__(name="mastodon")
        self.access_token = access_token or settings.MASTODON_ACCESS_TOKEN
        self.api_base_url = api_base_url or settings.MASTODON_API_BASE_URL

        if not self.access_token:
            raise ValueError("Mastodon access token 未配置")

        self.default_limit = default_limit
        self._client = Mastodon(
            access_token=self.access_token,
            api_base_url=self.api_base_url,
        )

    def fetch(
        self,
        query: str,
        limit: Optional[int] = None,
        language: Optional[str] = None,
        resolve: bool = True,
    ) -> List[Document]:
        limit = min(limit or self.default_limit, 40)
        try:
            response = self._client.search_v2(
                q=query,
                limit=limit,
                resolve=resolve,
                type="statuses",
            )
        except MastodonError as exc:
            logger.error(f"Mastodon 搜索失败: {exc}")
            return []

        statuses = response.get("statuses", []) if isinstance(response, dict) else []
        documents: List[Document] = []
        for status in statuses:
            if language and status.get("language") and status.get("language") != language:
                continue
            favourites = status.get("favourites_count")
            try:
                score = float(favourites) if favourites is not None else None
            except (TypeError, ValueError):
                score = None

            documents.append(
                Document(
                    title=status.get("spoiler_text")
                    or f"{status.get('account', {}).get('acct', 'user')} 的动态",
                    content=_strip_html(status.get("content", "")),
                    url=status.get("url") or status.get("uri"),
                    source="mastodon",
                    timestamp=_parse_datetime(status.get("created_at")),
                    score=score,
                    doc_type="social_post",
                    metadata={
                        "account": status.get("account", {}).get("acct"),
                        "followers": status.get("account", {}).get("followers_count"),
                        "language": status.get("language"),
                        "sensitive": status.get("sensitive"),
                        "id": status.get("id"),
                        "tags": [tag.get("name") for tag in status.get("tags", [])],
                    },
                )
            )
        return documents

