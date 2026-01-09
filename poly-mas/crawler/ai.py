"""
AI query optimization utilities for crawler service.
"""

from __future__ import annotations

import json
from typing import List

from loguru import logger
from openai import OpenAI

from ..config import settings


SYSTEM_PROMPT = """你是一个信息检索专家，负责根据给定主题生成更具操作性的搜索查询。搜索用于预测事件结果
输出要求：
1. 使用 JSON 数组，数组中每个元素是一个字符串
2. 至少生成 3 个彼此差异明显、覆盖面更广的中文或英文查询
3. 不要包含多余说明或Markdown，仅返回合法JSON
"""


class AIQueryOptimizer:
    """
    使用 LLM 生成更优的查询。
    """

    def __init__(self) -> None:
        api_key = settings.INSIGHT_ENGINE_API_KEY
        model_name = settings.INSIGHT_ENGINE_MODEL_NAME
        if not api_key or not model_name:
            raise ValueError("缺少 INSIGHT 引擎的 API Key 或模型名称，无法进行查询优化。")
        client_kwargs = {"api_key": api_key}
        if settings.INSIGHT_ENGINE_BASE_URL:
            client_kwargs["base_url"] = settings.INSIGHT_ENGINE_BASE_URL
        self._client = OpenAI(**client_kwargs)
        self._model = model_name

    def optimize(self, query: str, count: int = 3) -> List[str]:
        if not query:
            return []

        user_prompt = (
            f"原始检索词：{query}\n"
            f"需要生成 {count} 个改写查询，用于获取更多社交媒体帖子。"
        )

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.4,
                top_p=0.9,
            )
            content = response.choices[0].message.content if response.choices else ""
        except Exception as exc:
            logger.error(f"LLM 查询优化失败: {exc}")
            return []

        try:
            suggestions = json.loads(content or "[]")
            if isinstance(suggestions, list):
                filtered = [str(item).strip() for item in suggestions[:count] if item]
                return [s for s in filtered if s]
        except json.JSONDecodeError:
            logger.warning("LLM 返回非 JSON，忽略。")

        return []

