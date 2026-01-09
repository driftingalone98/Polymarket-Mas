"""
Crawler 数据库模块：负责持久化抓取到的帖子内容。
"""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Iterable, Optional

from loguru import logger

from agents.config import settings

from .base import Document


SCHEMA = """
CREATE TABLE IF NOT EXISTS crawler_posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL UNIQUE,
    title TEXT,
    content TEXT,
    score REAL,
    published_date TEXT,
    source TEXT,
    type TEXT NOT NULL,
    metadata TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


class CrawlerStorage:
    """
    简单的SQLite存储，用于保存抓取内容。
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = Path(db_path or settings.CRAWLER_DB_PATH).expanduser()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def save_documents(self, documents: Iterable[Document]) -> int:
        """
        批量保存 Document，返回成功写入数量。
        """
        docs = list(documents)
        if not docs:
            return 0

        rows = []
        for doc in docs:
            if not doc.url or not doc.doc_type:
                # type 和 url 为必填字段
                continue
            rows.append(
                (
                    doc.url,
                    doc.title,
                    doc.content,
                    doc.score,
                    (doc.timestamp.isoformat() if doc.timestamp else None),
                    doc.source,
                    doc.doc_type,
                    json.dumps(doc.metadata, ensure_ascii=False) if doc.metadata else None,
                )
            )

        if not rows:
            return 0

        with self._lock, self._connect() as conn:
            conn.executemany(
                """
                INSERT OR IGNORE INTO crawler_posts
                (url, title, content, score, published_date, source, type, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            affected = conn.total_changes
            logger.info(f"[CrawlerStorage] 保存 {affected} 条帖子")
            return affected

