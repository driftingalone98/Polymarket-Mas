"""
此脚本将复杂的 Nty News API 功能分解为一系列目标明确、参数极少的独立工具，
专为 AI Agent 调用而设计
选择合适的工具，无需理解复杂的参数组合。

核心特性:
- 多种搜索工具: 提供基础新闻搜索、24小时最新新闻、本周新闻、按日期范围搜索等多种搜索工具。

主要工具:
- basic_search_news: 执行标准、快速的通用新闻搜索。
- search_news_last_24_hours: 获取24小时内的最新动态。
- search_news_last_week: 获取过去一周的主要报道。
"""

import os
import json
import sys
from typing import List, Dict, Any, Optional, Literal

from loguru import logger


# 运行前请确保已安装 requests 库: pip install requests
try:
    import requests
except ImportError:
    raise ImportError("requests 库未安装，请运行 `pip install requests` 进行安装。")

# 添加utils目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(os.path.dirname(current_dir))
utils_dir = os.path.join(root_dir, 'utils')
if utils_dir not in sys.path:
    sys.path.append(utils_dir)

from retry_helper import with_graceful_retry, SEARCH_API_RETRY_CONFIG

# --- 1. 数据结构定义 ---
from dataclasses import dataclass, field

@dataclass
class SearchResult:
    """网页搜索结果"""
    name: str
    url: str
    snippet: str
    display_url: Optional[str] = None
    published_date: Optional[str] = None
    




@dataclass
class NtyNewsResponse:
    """封装 Nty News API 的完整返回结果，以便在工具间传递"""
    query: str
    conversation_id: Optional[str] = None
    answer: Optional[str] = None  # AI生成的总结答案
    follow_ups: List[str] = field(default_factory=list) # AI生成的追问
    results: List[SearchResult] = field(default_factory=list)


# --- 2. 核心客户端与专用工具集 ---

class NtyNewsAgency:
    """
    一个包含多种专用多模态搜索工具的客户端。
    每个公共方法都设计为供 AI Agent 独立调用的工具。
    """

    NTY_NEWS_BASE_URL = "https://api.nytimes.com/svc/search/v2/articlesearch.json"
    NTY_NEWS_HISTORY_URL =  "https://api.nytimes.com/svc/archive/v1"


    def __init__(self, api_key: Optional[str] = None):
        """
        初始化客户端。
        Args:
            api_key: Nty News API密钥，若不提供则从环境变量 NTY_NEWS_API_KEY 读取。
        """
        if api_key is None:
            api_key = api_key
            if not api_key:
                raise ValueError("Nty News API Key未找到！请设置 NTY_NEWS_API_KEY 环境变量或在初始化时提供")
        self.api_key = api_key
        self._headers = {
            'Content-Type': 'application/json',
            'Accept': '*/*'
        }

    def _parse_search_response(self, response_dict: Dict[str, Any], query: str) -> NtyNewsResponse:
        """从API的原始字典响应中解析出结构化的NtyNewsResponse对象"""

        final_response = NtyNewsResponse(query=query)
        final_response.results =[]

        for webpage in response_dict.get('response', {}).get('docs', []):
            final_response.results.append(SearchResult(
                name=webpage.get('headline', {}).get('main'),
                url=webpage.get('web_url'),
                snippet=webpage.get('abstract'),
                display_url=webpage.get('web_url'),
                published_date=webpage.get('pub_date')
            ))
        
        return final_response


    @with_graceful_retry(SEARCH_API_RETRY_CONFIG, default_return=NtyNewsResponse(query="搜索失败"))
    def _search_internal(self, **kwargs) -> NtyNewsResponse:
        """内部通用的搜索执行器，所有工具最终都调用此方法"""
        query = kwargs.get("query", "Unknown Query")
        

        url = self.NTY_NEWS_BASE_URL + "?q=" + query + "&api-key=" + self.api_key
        try:
            response = requests.get(url, headers=self._headers, timeout=30)
            response.raise_for_status()  # 如果HTTP状态码是4xx或5xx，则抛出异常

            response_dict = response.json()
            
            if response_dict.get("status") != "OK":
                logger.error(f"API返回错误: {response_dict.get('msg', '未知错误')}")
                return NtyNewsResponse(query=query)

            return self._parse_search_response(response_dict, query)

        except requests.exceptions.RequestException as e:
            logger.exception(f"搜索时发生网络错误: {str(e)}")
            raise e  # 让重试机制捕获并处理
        except Exception as e:
            logger.exception(f"处理响应时发生未知错误: {str(e)}")
            raise e  # 让重试机制捕获并处理

    # --- Agent 可用的工具方法 ---

    def basic_search_news(self, query: str, max_results: int = 10) -> NtyNewsResponse:
        """
        【工具】普通搜索: 获取关于某个主题的最新动态。
        """
        logger.info(f"--- TOOL: 纯网页搜索 (query: {query}) ---")
        return self._search_internal(
            query=query,
            count=max_results
        )

    def search_last_24_hours(self, query: str, max_results: int = 10) -> NtyNewsResponse:
        """
        【工具】搜索24小时内信息: 获取关于某个主题的最新动态。
        此工具专门查找过去24小时内发布的内容。适用于追踪突发事件或最新进展。
        """
        logger.info(f"--- TOOL: 搜索24小时内信息 (query: {query}) ---")
        query = query + "&begin_date=" + (datetime.now() - timedelta(days=1)).strftime('%Y%m%d') + "&end_date=" + datetime.now().strftime('%Y%m%d')
        return self._search_internal(query=query, count=max_results)

    def search_last_week(self, query: str, max_results: int = 10) -> NtyNewsResponse:
        """
        【工具】搜索本周信息: 获取关于某个主题过去一周内的主要报道。
        适用于进行周度舆情总结或回顾。
        """
        logger.info(f"--- TOOL: 搜索本周信息 (query: {query}) ---")
        query = query + "&begin_date=" + (datetime.now() - timedelta(days=7)).strftime('%Y%m%d') + "&end_date=" + datetime.now().strftime('%Y%m%d')
        return self._search_internal(query=query, count=max_results)
    def search_news_by_date(self, query: str, start_date: str, end_date: str, max_results: int = 10) -> NtyNewsResponse:
        """
        【工具】按日期范围搜索: 在一个明确的历史时间段内搜索新闻。
        适用于需要对特定历史事件进行分析的场景。
        """
        logger.info(f"--- TOOL: 按日期范围搜索 (query: {query}, start_date: {start_date}, end_date: {end_date}) ---")
        query = query + "&begin_date=" + start_date + "&end_date=" + end_date
        return self._search_internal(query=query, count=max_results)

# --- 3. 测试与使用示例 ---

def print_response_summary(response: NtyNewsResponse):
    """简化的打印函数，用于展示测试结果"""
    if not response or not response.query:
        logger.error("未能获取有效响应。")
        return

    logger.info(f"\n查询: '{response.query}' | 会话ID: {response.conversation_id}")
    if response.answer:
        logger.info(f"AI摘要: {response.answer[:150]}...")

    logger.info(f"找到 {len(response.results)} 个网页")

    
    if response.results:
        first_result = response.results[0]
        logger.info(f"第一条网页结果: {first_result.name}")


    logger.info("-" * 60)


if __name__ == "__main__":
    # 在运行前，请确保您已设置 BOCHA_API_KEY 环境变量

    try:
        # 初始化多模态搜索客户端，它内部包含了所有工具
        search_client = NtyNewsAgency()

        # 场景1: Agent进行一次常规的、需要AI总结的综合搜索
        response1 = search_client.comprehensive_search(query="人工智能对未来教育的影响")
        print_response_summary(response1)

        # 场景2: Agent需要查询特定结构化信息 - 天气
        response2 = search_client.search_for_structured_data(query="上海明天天气怎么样")
        print_response_summary(response2)
        # 深度解析第一个模态卡



        # 场景3: Agent需要查询特定结构化信息 - 股票
        response3 = search_client.search_for_structured_data(query="东方财富股票")
        print_response_summary(response3)

        # 场景4: Agent需要追踪某个事件的最新进展
        response4 = search_client.search_last_24_hours(query="C929大飞机最新消息")
        print_response_summary(response4)

        # 场景5: Agent只需要快速获取网页信息，不需要AI总结
        response5 = search_client.web_search_only(query="Python dataclasses用法")
        print_response_summary(response5)

        # 场景6: Agent需要回顾一周内关于某项技术的新闻
        response6 = search_client.search_last_week(query="量子计算商业化")
        print_response_summary(response6)

    except ValueError as e:
        logger.exception(f"初始化失败: {e}")
        logger.error("请确保 BOCHA_API_KEY 环境变量已正确设置。")
    except Exception as e:
        logger.exception(f"测试过程中发生未知错误: {e}")