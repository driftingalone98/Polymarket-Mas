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
from datetime import datetime, timedelta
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
class FredSerieData:
    """网页搜索结果"""
    realtime_start: Optional[str] = None
    realtime_end: Optional[str] = None
    date: Optional[str] = None
    value: Optional[str] = None


@dataclass
class FredSerieInfo:
    """Fred Release"""
    series_id: Optional[str] = None
    realtime_start: Optional[str] = None
    realtime_end: Optional[str] = None
    title: Optional[str] = None
    observation_start: Optional[str] = None
    observation_end: Optional[str] = None
    frequency: Optional[str] = None
    units: Optional[str] = None
    notes: Optional[str] = None

@dataclass
class FredSerieBaseResponse:
    """Fred Series Data"""
    realtime_start: Optional[str] = None
    realtime_end: Optional[str] = None
    results: List[FredSerieInfo] = field(default_factory=list)
    seriess: List[FredSerieInfo] = field(default_factory=list)  # 用于 release/series 响应

@dataclass
class FredRelease:
    """Fred Release"""
    release_id: str
    name: str
    notes: str


@dataclass
class FredSerieDataResponse:
    """封装 Fred Serie Data API 的完整返回结果，以便在工具间传递"""
    series_id: Optional[str] = None
    query: Optional[str] = None
    results: List[FredSerieData] = field(default_factory=list)


# --- 2. 核心客户端与专用工具集 ---

class FredSerieDataAgency:
    """
    一个包含多种专用多模态搜索工具的客户端。
    每个公共方法都设计为供 AI Agent 独立调用的工具。
    """

    FRED_NEWS_BASE_URL = "https://api.stlouisfed.org/fred"



    def __init__(self, api_key: Optional[str] = None):
        """
        初始化客户端。
        Args:
            api_key: Fred API密钥，若不提供则从环境变量 FRED_API_KEY 读取。
        """
        if api_key is None:
            api_key = api_key
            if not api_key:
                raise ValueError("Fred API Key未找到！请设置 FRED_API_KEY 环境变量或在初始化时提供")
        self.api_key = api_key
        self._headers = {
            'Content-Type': 'application/json',
            
        }

    def _parse_search_response(self, response_dict: Dict[str, Any], query: str) -> FredSerieDataResponse:
        """从API的原始字典响应中解析出结构化的NtyNewsResponse对象"""

        final_response = FredSerieDataResponse()
        final_response.results = []
        for serie_data in response_dict.get('observations', {}):
        
            if serie_data.get('date') is not None and datetime.strptime(serie_data.get('date'), '%Y-%m-%d') > datetime.now() - timedelta(days=365*5):    
                final_response.results.append(FredSerieData(
                    realtime_start=serie_data.get('realtime_start'),
                    realtime_end=serie_data.get('realtime_end'),
                    date=serie_data.get('date'),
                    value=serie_data.get('value')
                ))
        
        return final_response

    def _parse_fred_release_series_response(self, response_dict: Dict[str, Any], release_id: str) -> FredSerieBaseResponse:
        """从API的原始字典响应中解析出结构化的FredRelease对象"""
        
        final_response = FredSerieBaseResponse()
        
        final_response.realtime_start = response_dict.get('realtime_start')
        final_response.realtime_end = response_dict.get('realtime_end')
        final_response.seriess = []  
        for serie in response_dict.get('seriess', []):
            final_response.seriess.append(FredSerieInfo(
                series_id=serie.get('id'),
                realtime_start=serie.get('realtime_start'),
                realtime_end=serie.get('realtime_end'),
                title=serie.get('title'),
                observation_start=serie.get('observation_start'),
                observation_end=serie.get('observation_end'),
                frequency=serie.get('frequency'),
                units=serie.get('units'),
                # notes=serie.get('notes')
            ))
        
        return final_response
    def _parse_fred_release_response(self, response_dict: Dict[str, Any]) -> List[FredRelease]:
        """从API的原始字典响应中解析出结构化的FredReleaseList对象"""
        final_response = []
        for release in response_dict.get('releases', []):
            final_response.append(FredRelease(
                release_id=release.get('id'),
                name=release.get('name'),
                notes=release.get('notes')
            ))
        return final_response

    @with_graceful_retry(SEARCH_API_RETRY_CONFIG, default_return=FredSerieDataResponse(series_id="搜索失败"))
    def _search_internal(self, **kwargs) -> FredSerieDataResponse:
        """内部通用的搜索执行器，所有工具最终都调用此方法"""
        query = kwargs.get("query", "Unknown Query")
        path = kwargs.get("path", "Unknown Path")

        url = self.FRED_NEWS_BASE_URL + path + "?" + query + "&api_key=" + self.api_key + "&file_type=json"
        logger.info(f"--- TOOL: 搜索Fred数据 (url: {url}) ---")
        try:
            response = requests.get(url, headers=self._headers)
            response.raise_for_status()  # 如果HTTP状态码是4xx或5xx，则抛出异常

            response_dict = response.json()
            
            return response_dict

        except requests.exceptions.RequestException as e:
            logger.exception(f"搜索时发生网络错误: {str(e)}")
            raise e  # 让重试机制捕获并处理
        except Exception as e:
            logger.exception(f"处理响应时发生未知错误: {str(e)}")
            raise e  # 让重试机制捕获并处理

    # --- Agent 可用的工具方法 ---

    def search_fred_data(self, series_id: str) -> FredSerieDataResponse:
        """
        【工具】搜索Fred数据: 获取关于某个主题的最新动态。
        """
        logger.info(f"--- TOOL: 搜索Fred数据 (series_id: {series_id}) ---")
        query = f"series_id={series_id}"
        response = self._search_internal(
            path="/series/observations",
            query=query
        )
        # 检查返回类型：如果是对象（重试失败），直接返回；如果是字典，解析
        if isinstance(response, FredSerieDataResponse):
            # 重试失败，返回默认对象
            return response
        # 正常情况，解析字典
        return self._parse_search_response(response, series_id)

    def search_fred_release(self, release_id: str) -> FredSerieBaseResponse:
        """
        【工具】搜索Fred发布: 获取关于某个主题的series列表。
        """
        
        query = f"release_id={release_id}"
        logger.info(f"--- TOOL: 搜索Fred发布 (query: {query}) ---")
        response = self._search_internal(
            path="/release/series",
            query=query
        )
        # 检查返回类型：如果是对象（重试失败），返回空的 FredSerieBaseResponse
        if isinstance(response, FredSerieDataResponse):
            # 重试失败，返回空响应
            return FredSerieBaseResponse()
        # 正常情况，解析字典
        return self._parse_fred_release_series_response(response, release_id)
    
    def get_fred_releases(self) -> List[FredRelease]:
        """
        【工具】获取Fred发布列表。
        """
        
        response = self._search_internal(
            path="/releases",
        )
        # 检查返回类型：如果是对象（重试失败），返回空列表
        if isinstance(response, FredSerieDataResponse):
            # 重试失败，返回空列表
            return []
        # 正常情况，解析字典
        return self._parse_fred_release_response(response)


   

# --- 3. 测试与使用示例 ---

def print_response_summary(response: FredSerieBaseResponse|FredSerieDataResponse |List[FredRelease]):
    """简化的打印函数，用于展示测试结果"""
    if isinstance(response, FredSerieBaseResponse):
        logger.info(f"\n查询: '{response.realtime_start}' | 会话ID: {response.realtime_end}")
        logger.info(f"找到 {len(response.seriess)} 个系列")
        serie_data = response.seriess[0]
        logger.info(f"第一条结果: {serie_data.date} | {serie_data.value}")
    elif isinstance(response, FredSerieDataResponse):
        # logger.info(f"\n查询: '{response.query}' | 会话ID: {response.conversation_id}")
        logger.info(f"找到 {len(response.results)} 个结果")
        serie_data = response.results[0]
        logger.info(f"第一条结果: {serie_data.date} | {serie_data.value}")
    else:
        logger.info(f"找到 {len(response)} 个发布")
        for release in response:
            logger.info(f"发布: {release.name} | {release.notes}")
    logger.info("-" * 60)

if __name__ == "__main__":

    try:
        # 初始化多模态搜索客户端，它内部包含了所有工具
        search_client = FredSerieDataAgency(api_key="5e5971254a64707938c2e31a436b097a")

        # 场景1: Agent进行一次常规的、需要AI总结的综合搜索
        # response1 = search_client.search_fred_data(series_id="STICKCPIXSHLTRM158SFRBATL")
        # print_response_summary(response1)

        # 场景2: Agent需要查询特定结构化信息 - 天气
        # response2 = search_client.search_fred_release(release_id="313")
        # print_response_summary(response2)
        response3 = search_client.get_fred_releases()
        print_response_summary(response3)

    except ValueError as e:
        logger.exception(f"初始化失败: {e}")
        logger.error("请确保 BOCHA_API_KEY 环境变量已正确设置。")
    except Exception as e:
        logger.exception(f"测试过程中发生未知错误: {e}")