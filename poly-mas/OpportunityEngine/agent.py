"""
Deep Search Agent主类
整合所有模块，实现完整的深度搜索流程
"""

import json
import os
import re
from datetime import datetime
from typing import Optional, Dict, Any, List, Union

from .llms import LLMClient
from .nodes import (
    ReportStructureNode,
    FirstSearchNode,
    ReflectionNode,
    FirstSummaryNode,
    ReflectionSummaryNode,
    ReportFormattingNode
)
from .state import State
from .tools import PolymarketAgency, PolymarketResponse, keyword_optimizer
from .utils import Config, load_config, format_search_results_for_prompt
from .utils.text_processing import (
    remove_reasoning_from_output,
    clean_json_tags,
    extract_clean_response,
    fix_incomplete_json
)
from loguru import logger


class DeepSearchAgent:
    """Deep Search Agent主类"""
    
    def __init__(self, config: Optional[Config] = None):
        """
        初始化Deep Search Agent
        
        Args:
            config: 配置对象，如果不提供则自动加载
        """
        # 加载配置
        self.config = config or load_config()
        
        # 初始化LLM客户端
        self.llm_client = self._initialize_llm()
        
        # 设置数据库环境变量（同时设置 DB_* 和 POSTGRES_* 以兼容不同模块）
        db_host = self.config.db_host or ""
        db_user = self.config.db_user or ""
        db_password = self.config.db_password or ""
        db_name = self.config.db_name or ""
        db_port = str(self.config.db_port)
        db_charset = self.config.db_charset
        
        # DB_* 格式（用于通用数据库配置）
        os.environ["DB_HOST"] = db_host
        os.environ["DB_USER"] = db_user
        os.environ["DB_PASSWORD"] = db_password
        os.environ["DB_NAME"] = db_name
        os.environ["DB_PORT"] = db_port
        os.environ["DB_CHARSET"] = db_charset
        
        # POSTGRES_* 格式（用于 polymarket_db.py）
        os.environ["POSTGRES_HOST"] = db_host or "localhost"
        os.environ["POSTGRES_USER"] = db_user or "root"
        os.environ["POSTGRES_PASSWORD"] = db_password or ""
        os.environ["POSTGRES_DB"] = db_name or "polymarket_db"
        os.environ["POSTGRES_PORT"] = db_port or "5432"
        
        # 初始化搜索工具集
        self.search_agency = PolymarketAgency()

        # 初始化情感分析器
        self.sentiment_analyzer = None  # 暂时禁用，专注于机会检测
        
        # 初始化节点
        self._initialize_nodes()
        
        # 状态
        self.state = State()
        
        # 确保输出目录存在
        os.makedirs(self.config.output_dir, exist_ok=True)
        
        logger.info(f"Opportunity Agent已初始化")
        logger.info(f"使用LLM: {self.llm_client.get_model_info()}")
        logger.info(f"搜索工具集: PolymarketAgency (支持13种工具)")
        logger.info(f"  感知层(4): search_events, get_markets, get_market_prices, get_order_book")
        logger.info(f"  计算层(3): calculate_implied_probability, calculate_expected_return, calculate_correlation")
        logger.info(f"  聚合层(6): detect_probability_arbitrage, detect_liquidity_arbitrage, detect_cross_market_arbitrage,")
        logger.info(f"            detect_efficiency_arbitrage, detect_temporal_arbitrage, assess_execution_risk")
    
    def _initialize_llm(self) -> LLMClient:
        """初始化LLM客户端"""
        return LLMClient(
            api_key=self.config.llm_api_key,
            model_name=self.config.llm_model_name,
            base_url=self.config.llm_base_url,
        )
    
    def _initialize_nodes(self):
        """初始化处理节点"""
        self.first_search_node = FirstSearchNode(self.llm_client)
        self.reflection_node = ReflectionNode(self.llm_client)
        self.first_summary_node = FirstSummaryNode(self.llm_client)
        self.reflection_summary_node = ReflectionSummaryNode(self.llm_client)
        self.report_formatting_node = ReportFormattingNode(self.llm_client)
    
    def _validate_date_format(self, date_str: str) -> bool:
        """
        验证日期格式是否为YYYY-MM-DD
        
        Args:
            date_str: 日期字符串
            
        Returns:
            是否为有效格式
        """
        if not date_str:
            return False
        
        # 检查格式
        pattern = r'^\d{4}-\d{2}-\d{2}$'
        if not re.match(pattern, date_str):
            return False
        
        # 检查日期是否有效
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return True
        except ValueError:
            return False

    def _filter_params_for_tool(self, tool_name: str, all_params: dict) -> dict:
        """
        根据工具类型过滤参数

        Args:
            tool_name: 工具名称
            all_params: 所有参数字典

        Returns:
            过滤后的参数字典
        """
        # 【聚合层工具】参数限制
        aggregation_layer_tools = {
            "detect_probability_arbitrage",
            "detect_cross_market_arbitrage",
            "detect_liquidity_arbitrage",
            "detect_efficiency_arbitrage",
            "detect_temporal_arbitrage",
        }

        # assess_execution_risk 是特殊的聚合层工具，需要 market_ids 参数
        if tool_name == "assess_execution_risk":
            filtered = {}
            # 只传递 limit 和 market_ids
            for key in ["limit", "market_ids"]:
                value = all_params.get(key)
                if value is not None and value != "":
                    filtered[key] = value
            return filtered

        elif tool_name in aggregation_layer_tools:
            # 聚合层工具只传递 limit 参数
            limit_val = all_params.get("limit", 10)
            if limit_val and str(limit_val).strip():
                return {"limit": int(limit_val)}
            return {"limit": 10}
        else:
            # 【感知层工具】和【计算层工具】接受所有参数
            filtered = {}
            for key, value in all_params.items():
                if value is not None and value != "":
                    filtered[key] = value
            return filtered

    def execute_search_tool(self, tool_name: str, query: str, **kwargs) -> PolymarketResponse:
        """
        执行指定的工具（支持感知层、计算层、聚合层三层架构）

        Args:
            tool_name: 工具名称
                【感知层工具】获取原始市场数据:
                - "search_events": 搜索Event（使用keyword_optimizer优化）
                - "get_markets": 获取Market列表
                - "get_market_prices": 获取实时价格
                - "get_order_book": 获取订单簿深度
                【计算层工具】精确的数学计算:
                - "calculate_implied_probability": 计算隐含概率
                - "calculate_expected_return": 计算预期收益
                - "calculate_correlation": 计算市场相关性
                【聚合层工具】完整的套利检测流程:
                - "detect_probability_arbitrage": 概率套利检测
                - "detect_liquidity_arbitrage": 流动性套利检测
                - "detect_cross_market_arbitrage": 跨市场套利检测
                - "detect_efficiency_arbitrage": 效率套利检测
                - "detect_temporal_arbitrage": 时间套利检测
                - "assess_execution_risk": 执行风险评估
            query: 搜索关键词/事件描述
            **kwargs: 工具相关参数
                【通用参数】
                - min_return: 最小预期收益，如'5%'或'0.05'
                - risk_level: 风险承受能力，可选值：low, medium, high
                - time_window: 时间窗口，如'1h'、'24h'、'1week'
                - market_type: 市场类型：Politics, Sports, Crypto, Finance, Geopolitics, Earnings, Tech, Culture, World, Economy, Trump, Elections, Mentions
                - position_size: 仓位大小，如'1000'或'small'
                - execution_time: 执行时间（小时）
                【感知层参数】
                - category: 市场类别：Politics, Sports, Crypto, Finance等
                - date_range: 日期范围，如2025-12-25
                - event_id: Event ID
                - limit: 结果数量限制
                - market_ids: Market ID列表，单个或多个，如M001或M001,M002
                - depth: 订单簿深度
                【计算层参数】
                - yes_price: Yes价格，如0.45
                - no_price: No价格，如0.52
                - arbitrage_type: 套利类型，如probability、liquidity、cross_market

        Returns:
            PolymarketResponse对象（包含工具执行结果）
        """
        logger.info(f"  🔧 调用工具: {tool_name}")
        logger.info(f"     查询: {query}")
        if kwargs:
            logger.info(f"     参数: {kwargs}")

        # 【感知层工具 - search_events】使用关键词优化
        if tool_name == "search_events":
            # 使用keyword_optimizer优化查询
            optimized_response = keyword_optimizer.optimize_keywords(
                original_query=query,
                context=f"使用{tool_name}工具进行查询"
            )

            logger.info(f"  🔍 原始查询: '{query}'")
            logger.info(f"  ✨ 优化后关键词: {optimized_response.optimized_keywords}")

            # 如果优化失败（0个关键词），使用原始查询
            if not optimized_response.optimized_keywords:
                logger.info(f"  ⚠️  关键词优化失败，使用原始查询")
                optimized_response.optimized_keywords = [query]

            # 使用优化后的关键词进行多次查询并整合结果
            all_results = []
            total_count = 0

            # 确保limit是整数
            limit_val = kwargs.get('limit', 20)
            try:
                limit = int(limit_val) if limit_val else 20
            except:
                limit = 20

            limit_per_keyword = max(limit // len(optimized_response.optimized_keywords), 5)

            for keyword in optimized_response.optimized_keywords:
                logger.info(f"    查询关键词: '{keyword}'")
                try:
                    response = self.search_agency.search_events(keyword, limit=limit_per_keyword)

                    if response.results:
                        logger.info(f"     找到 {len(response.results)} 个Events")
                        all_results.extend(response.results)
                        total_count += len(response.results)
                    else:
                        logger.info(f"     未找到结果")

                except Exception as e:
                    logger.info(f"     查询'{keyword}'时出错: {str(e)}")
                    continue

            # 去重
            unique_results = self._deduplicate_results(all_results)
            logger.info(f"  总计找到 {total_count} 个Events，去重后 {len(unique_results)} 个")

            # 构建整合后的响应
            return PolymarketResponse(
                tool_name="search_events_optimized",
                parameters={
                    "original_query": query,
                    "optimized_keywords": optimized_response.optimized_keywords,
                    "optimization_reasoning": optimized_response.reasoning,
                    **kwargs
                },
                results=unique_results,
                results_count=len(unique_results)
            )

        elif tool_name == "get_markets":
            return self.search_agency.get_markets(query, **kwargs)
        elif tool_name == "get_market_prices":
            return self.search_agency.get_market_prices(query, **kwargs)
        elif tool_name == "get_order_book":
            return self.search_agency.get_order_book(query, **kwargs)

        # 【计算层工具】精确的数学计算
        elif tool_name == "calculate_implied_probability":
            return self.search_agency.calculate_implied_probability(query, **kwargs)
        elif tool_name == "calculate_expected_return":
            return self.search_agency.calculate_expected_return(query, **kwargs)
        elif tool_name == "calculate_correlation":
            return self.search_agency.calculate_correlation(query, **kwargs)

        # 【聚合层工具】完整的套利检测流程
        elif tool_name == "detect_probability_arbitrage":
            return self.search_agency.detect_probability_arbitrage(query, **kwargs)
        elif tool_name == "detect_liquidity_arbitrage":
            return self.search_agency.detect_liquidity_arbitrage(query, **kwargs)
        elif tool_name == "detect_cross_market_arbitrage":
            return self.search_agency.detect_cross_market_arbitrage(query, **kwargs)
        elif tool_name == "detect_efficiency_arbitrage":
            return self.search_agency.detect_efficiency_arbitrage(query, **kwargs)
        elif tool_name == "detect_temporal_arbitrage":
            return self.search_agency.detect_temporal_arbitrage(query, **kwargs)
        elif tool_name == "assess_execution_risk":
            return self.search_agency.assess_execution_risk(query, **kwargs)

        else:
            # 工具不存在处理
            logger.info(f"  ⚠️  未知工具: {tool_name}，返回空结果")
            return PolymarketResponse(
                tool_name=tool_name,
                parameters={"query": query, **kwargs},
                error_message=f"未知工具: {tool_name}",
                results=[]
            )

    def _expand_events_to_markets(self, events_response: PolymarketResponse, query: str) -> PolymarketResponse:
        """
        智能分层获取：将events展开为markets和tokens

        流程：
        1. 从events_response中获取events
        2. LLM智能选取3-5个重要events
        3. 对选中的events调用get_markets
        4. 获取markets的详细信息（价格、订单簿等）

        Args:
            events_response: search_events的响应
            query: 原始查询

        Returns:
            包含markets信息的PolymarketResponse
        """
        logger.info(f"    [步骤1] 收集events信息...")

        # 收集所有events的信息
        events_list = []
        for result in events_response.results:
            event_info = result.details
            events_list.append({
                "event_id": event_info.get("event_id", ""),
                "title": event_info.get("title", ""),
                "description": event_info.get("description", ""),
                "markets_count": event_info.get("markets_count", 0),
                "end_date": event_info.get("end_date", ""),
                "start_date": event_info.get("start_date", "")
            })

        if not events_list:
            logger.info(f"    ⚠️  没有找到events")
            return events_response

        logger.info(f"    找到 {len(events_list)} 个events")

        # Step 2: LLM筛选重要events（如果超过5个）
        selected_event_ids = [e["event_id"] for e in events_list]

        if len(events_list) > 5:
            logger.info(f"    [步骤2] LLM智能筛选重要events...")
            selected_event_ids = self._llm_select_events(query, events_list)

            if not selected_event_ids:
                logger.info(f"     LLM筛选失败，使用前5个")
                selected_event_ids = [e["event_id"] for e in events_list[:5]]

        logger.info(f"    选中 {len(selected_event_ids)} 个events")

        # Step 3: 对选中的events获取markets
        logger.info(f"    [步骤3] 获取markets信息...")
        all_results = []
        market_limit_per_event = 5  # 每个event最多获取5个markets

        for event_id in selected_event_ids:
            try:
                markets_response = self.search_agency.get_markets(
                    query=event_id,
                    event_id=event_id,
                    limit=market_limit_per_event
                )

                if markets_response.results:
                    logger.info(f"     Event {event_id[:8]}...: {len(markets_response.results)} 个markets")
                    all_results.extend(markets_response.results)

            except Exception as e:
                logger.info(f"     获取Event {event_id[:8]}...的markets失败: {e}")
                continue

        logger.info(f"    [步骤4] 总计获取 {len(all_results)} 个markets")

        # 返回包含markets的响应
        return PolymarketResponse(
            tool_name="search_events_expanded",
            parameters={
                "original_query": query,
                "events_count": len(events_list),
                "selected_events": len(selected_event_ids),
                "markets_count": len(all_results)
            },
            results=all_results,
            results_count=len(all_results)
        )

    def _llm_select_events(self, query: str, events: List[Dict]) -> List[str]:
        """
        使用LLM从Events中智能选取重要的3-5个

        Args:
            query: 用户查询
            events: Events列表

        Returns:
            选中的event_id列表
        """
        try:
            # 准备输入数据（限制为20个events）
            events_data = []
            for event in events[:20]:
                events_data.append({
                    "event_id": event.get("event_id", ""),
                    "title": event.get("title", ""),
                    "description": event.get("description", ""),
                    "markets_count": event.get("markets_count", 0),
                    "end_date": event.get("end_date", "")
                })

            system_prompt = """你是一位专业的Polymarket市场分析师。你的任务是从搜索到的Events中，智能选取最值得深入分析的3-5个Events。

**选取原则**：
1. **相关性**：优先选择与用户查询最相关的events
2. **流动性**：优先选择活跃度高、markets数量多的events
3. **时间敏感性**：优先选择即将到期或最近有重大事件的markets
4. **多样性**：如果可能，选择不同类型的events以提供全面视角
5. **套利潜力**：优先选择可能存在套利机会的events

**输入格式**：
你将收到一个JSON，包含：
- query: 用户的原始查询
- events: 搜索到的events列表

**输出格式**：
请以JSON格式返回：
{
    "selected_events": ["event_id1", "event_id2", "event_id3", ...]
}

**重要**：
- 选择的events数量在3-5个之间
- 如果搜索结果少于5个，选择所有相关的events
"""

            user_prompt = json.dumps({
                "query": query,
                "events": events_data
            }, ensure_ascii=False)

            # 调用LLM
            response = self.llm_client.invoke(system_prompt, user_prompt)

            # 解析响应
            cleaned_output = remove_reasoning_from_output(response)
            cleaned_output = clean_json_tags(cleaned_output)

            try:
                result = json.loads(cleaned_output)
            except json.JSONDecodeError:
                result = extract_clean_response(cleaned_output)
                if "error" in result:
                    fixed_json = fix_incomplete_json(cleaned_output)
                    if fixed_json:
                        result = json.loads(fixed_json)
                    else:
                        return []

            selected_ids = result.get("selected_events", [])

            if selected_ids:
                logger.info(f"     LLM选取了 {len(selected_ids)} 个Events")
                return selected_ids[:5]  # 最多5个

            return []

        except Exception as e:
            logger.info(f"     LLM筛选失败: {str(e)}")
            return []

    def _deduplicate_results(self, results: List) -> List:
        """
        去重搜索结果
        """
        seen = set()
        unique_results = []

        for result in results:
            # 使用event_id或condition_id作为去重标识
            details = result.details
            identifier = details.get("event_id") or details.get("condition_id") or details.get("title", "")

            if identifier not in seen:
                seen.add(identifier)
                unique_results.append(result)

        return unique_results

    def research(self, query: str, save_report: bool = True) -> str:
        """
        执行深度研究
        
        Args:
            query: 研究查询
            save_report: 是否保存报告到文件
            
        Returns:
            最终报告内容
        """
        
        logger.info(f"开始深度研究: {query}")
        
        
        try:
            # Step 1: 生成报告结构
            self._generate_report_structure(query)

            # Step 2: 处理每个段落
            self._process_paragraphs()
            
            # Step 3: 生成最终报告
            final_report = self._generate_final_report()
            
            # Step 4: 保存报告
            if save_report:
                self._save_report(final_report)
            
            logger.info(f"\n{'='*60}")
            logger.info(f"深度研究完成！")
            logger.info(f"{'='*60}")
            
            return final_report
            
        except Exception as e:
            logger.info(f"研究过程中发生错误: {str(e)}")
            raise e
    
    def _generate_report_structure(self, query: str):
        """生成报告结构"""
        logger.info(f"\n[步骤 1] 生成报告结构...")
        
        # 创建报告结构节点
        report_structure_node = ReportStructureNode(self.llm_client, query)
        
        # 生成结构并更新状态
        self.state = report_structure_node.mutate_state(state=self.state)
        
        logger.info(f"报告结构已生成，共 {len(self.state.paragraphs)} 个段落:")
        for i, paragraph in enumerate(self.state.paragraphs, 1):
            logger.info(f"  {i}. {paragraph.title}")
    
    def _process_paragraphs(self):
        """处理所有段落"""
        total_paragraphs = len(self.state.paragraphs)
        
        for i in range(total_paragraphs):
            logger.info(f"\n[步骤 2.{i+1}] 处理段落: {self.state.paragraphs[i].title}")
            logger.info("-" * 50)
            
            # 初始搜索和总结
            self._initial_search_and_summary(i)
            
            # 反思循环
            self._reflection_loop(i)
            
            # 标记段落完成
            self.state.paragraphs[i].research.mark_completed()
            
            progress = (i + 1) / total_paragraphs * 100
            logger.info(f"段落处理完成 ({progress:.1f}%)")
    
    def _initial_search_and_summary(self, paragraph_index: int):
        """执行初始搜索和总结"""
        paragraph = self.state.paragraphs[paragraph_index]

        # 准备搜索输入
        search_input = {
            "title": paragraph.title,
            "content": paragraph.content
        }

        # 生成搜索查询和工具选择
        logger.info("  - 生成搜索查询...")
        search_output = self.first_search_node.run(search_input)
        search_query = search_output["search_query"]
        search_tool = search_output.get("search_tool", "search_topic_globally")  # 默认工具
        reasoning = search_output["reasoning"]
        
        logger.info(f"  - 搜索查询: {search_query}")
        logger.info(f"  - 选择的工具: {search_tool}")
        logger.info(f"  - 推理: {reasoning}")
        
        # 执行搜索
        logger.info("  - 执行套利检测工具...")

        # 准备套利检测参数（从LLM输出提取）
        all_params = {
            "min_return": search_output.get("min_return"),
            "risk_level": search_output.get("risk_level"),
            "time_window": search_output.get("time_window"),
            "market_type": search_output.get("market_type"),
            "position_size": search_output.get("position_size"),
            "execution_time": search_output.get("execution_time"),
            # 【感知层参数】
            "category": search_output.get("category"),
            "date_range": search_output.get("date_range"),
            "event_id": search_output.get("event_id"),
            "limit": search_output.get("limit"),
            "market_ids": search_output.get("market_ids"),
            "depth": search_output.get("depth"),
            # 【计算层参数】
            "yes_price": search_output.get("yes_price"),
            "no_price": search_output.get("no_price"),
            "arbitrage_type": search_output.get("arbitrage_type"),
        }

        # 根据工具类型过滤参数
        search_kwargs = self._filter_params_for_tool(search_tool, all_params)

        # 打印实际传递的参数
        for key, value in search_kwargs.items():
            logger.info(f"  - 参数 {key}: {value}")

        search_response = self.execute_search_tool(search_tool, search_query, **search_kwargs)

        # 【智能分层获取】如果工具是search_events，自动展开获取markets
        if search_tool == "search_events" and search_response and search_response.results:
            logger.info(f"  - 执行智能分层获取: events -> markets -> tokens")
            search_response = self._expand_events_to_markets(search_response, search_query)

        # 转换为兼容格式
        search_results = []
        if search_response and search_response.results:
            # 使用配置文件控制传递给LLM的结果数量，0表示不限制
            if self.config.max_search_results_for_llm > 0:
                max_results = min(len(search_response.results), self.config.max_search_results_for_llm)
            else:
                max_results = len(search_response.results)  # 不限制，传递所有结果
            for result in search_response.results[:max_results]:
                # 使用QueryResult的to_dict_for_llm方法转换为字典
                result_dict = result.to_dict_for_llm()
                # 添加额外字段用于Search对象
                search_results.append({
                    'title': result_dict.get('title', result.description),
                    'url': "",  # 套利机会没有url
                    'content': result_dict.get('content', ''),
                    'score': result.expected_return,  # 用预期收益作为评分
                    'raw_content': result_dict.get('content', ''),
                    'published_date': result.timestamp.isoformat() if result.timestamp else None,
                    'platform': result.type,  # 用机会类型作为平台
                    'content_type': "arbitrage_opportunity",
                    'author': "OpportunityEngine",
                    'engagement': {
                        'expected_return': f"{result.expected_return:.2%}",
                        'risk_level': result.risk_level,
                        'markets': result.markets,
                        'events': result.events
                    }
                })
        
        if search_results:
            logger.info(f"  - 找到 {len(search_results)} 个搜索结果")
            for j, result in enumerate(search_results, 1):
                date_info = f" (发布于: {result.get('published_date', 'N/A')})" if result.get('published_date') else ""
                logger.info(f"    {j}. {result['title'][:50]}...{date_info}")
        else:
            logger.info("  - 未找到搜索结果")
        
        # 更新状态中的搜索历史
        paragraph.research.add_search_results(search_query, search_results)
        
        # 生成初始总结
        logger.info("  - 生成初始总结...")
        summary_input = {
            "title": paragraph.title,
            "content": paragraph.content,
            "search_query": search_query,
            "search_results": format_search_results_for_prompt(
                search_results, self.config.max_content_length
            )
        }
        
        # 更新状态
        self.state = self.first_summary_node.mutate_state(
            summary_input, self.state, paragraph_index
        )
        
        logger.info("  - 初始总结完成")
    
    def _reflection_loop(self, paragraph_index: int):
        """执行反思循环"""
        paragraph = self.state.paragraphs[paragraph_index]
        
        for reflection_i in range(self.config.max_reflections):
            logger.info(f"  - 反思 {reflection_i + 1}/{self.config.max_reflections}...")
            
            # 准备反思输入
            reflection_input = {
                "title": paragraph.title,
                "content": paragraph.content,
                "paragraph_latest_state": paragraph.research.latest_summary
            }
            
            # 生成反思搜索查询
            reflection_output = self.reflection_node.run(reflection_input)
            search_query = reflection_output["search_query"]
            search_tool = reflection_output.get("search_tool", "search_topic_globally")  # 默认工具
            reasoning = reflection_output["reasoning"]
            
            logger.info(f"    反思查询: {search_query}")
            logger.info(f"    选择的工具: {search_tool}")
            logger.info(f"    反思推理: {reasoning}")
            
            # 执行反思搜索
            # 准备套利检测参数（从LLM输出提取）
            all_params = {
                "min_return": reflection_output.get("min_return"),
                "risk_level": reflection_output.get("risk_level"),
                "time_window": reflection_output.get("time_window"),
                "market_type": reflection_output.get("market_type"),
                "position_size": reflection_output.get("position_size"),
                "execution_time": reflection_output.get("execution_time"),
                # 【感知层参数】
                "category": reflection_output.get("category"),
                "date_range": reflection_output.get("date_range"),
                "event_id": reflection_output.get("event_id"),
                "limit": reflection_output.get("limit"),
                "market_ids": reflection_output.get("market_ids"),
                "depth": reflection_output.get("depth"),
                # 【计算层参数】
                "yes_price": reflection_output.get("yes_price"),
                "no_price": reflection_output.get("no_price"),
                "arbitrage_type": reflection_output.get("arbitrage_type"),
            }

            # 根据工具类型过滤参数
            search_kwargs = self._filter_params_for_tool(search_tool, all_params)

            # 打印实际传递的参数
            for key, value in search_kwargs.items():
                logger.info(f"    参数 {key}: {value}")

            search_response = self.execute_search_tool(search_tool, search_query, **search_kwargs)

            # 【智能分层获取】如果工具是search_events，自动展开获取markets
            if search_tool == "search_events" and search_response and search_response.results:
                logger.info(f"    - 执行智能分层获取: events -> markets -> tokens")
                search_response = self._expand_events_to_markets(search_response, search_query)

            # 转换为兼容格式
            search_results = []
            if search_response and search_response.results:
                # 使用配置文件控制传递给LLM的结果数量，0表示不限制
                if self.config.max_search_results_for_llm > 0:
                    max_results = min(len(search_response.results), self.config.max_search_results_for_llm)
                else:
                    max_results = len(search_response.results)  # 不限制，传递所有结果
                for result in search_response.results[:max_results]:
                    # 使用QueryResult的to_dict_for_llm方法转换为字典
                    result_dict = result.to_dict_for_llm()
                    search_results.append({
                        'title': result_dict.get('title', result.description),
                        'url': "",  # 套利机会没有url
                        'content': result_dict.get('content', ''),
                        'score': result.expected_return,  # 用预期收益作为评分
                        'raw_content': result_dict.get('content', ''),
                        'published_date': result.timestamp.isoformat() if result.timestamp else None,
                        'platform': result.type,  # 用机会类型作为平台
                        'content_type': "arbitrage_opportunity",
                        'author': "OpportunityEngine",
                        'engagement': {
                            'expected_return': f"{result.expected_return:.2%}",
                            'risk_level': result.risk_level,
                            'markets': result.markets,
                            'events': result.events
                        }
                    })
            
            if search_results:
                logger.info(f"    找到 {len(search_results)} 个反思搜索结果")
                for j, result in enumerate(search_results, 1):
                    date_info = f" (发布于: {result.get('published_date', 'N/A')})" if result.get('published_date') else ""
                    logger.info(f"      {j}. {result['title'][:50]}...{date_info}")
            else:
                logger.info("    未找到反思搜索结果")
            
            # 更新搜索历史
            paragraph.research.add_search_results(search_query, search_results)
            
            # 生成反思总结
            reflection_summary_input = {
                "title": paragraph.title,
                "content": paragraph.content,
                "search_query": search_query,
                "search_results": format_search_results_for_prompt(
                    search_results, self.config.max_content_length
                ),
                "paragraph_latest_state": paragraph.research.latest_summary
            }
            
            # 更新状态
            self.state = self.reflection_summary_node.mutate_state(
                reflection_summary_input, self.state, paragraph_index
            )
            
            logger.info(f"    反思 {reflection_i + 1} 完成")
    
    def _generate_final_report(self) -> str:
        """生成最终报告"""
        logger.info(f"\n[步骤 3] 生成最终报告...")
        
        # 准备报告数据
        report_data = []
        for paragraph in self.state.paragraphs:
            report_data.append({
                "title": paragraph.title,
                "paragraph_latest_state": paragraph.research.latest_summary
            })
        
        # 格式化报告
        try:
            final_report = self.report_formatting_node.run(report_data)
        except Exception as e:
            logger.info(f"LLM格式化失败，使用备用方法: {str(e)}")
            final_report = self.report_formatting_node.format_report_manually(
                report_data, self.state.report_title
            )
        
        # 更新状态
        self.state.final_report = final_report
        self.state.mark_completed()
        
        logger.info("最终报告生成完成")
        return final_report
    
    def _save_report(self, report_content: str):
        """保存报告到文件"""
        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        query_safe = "".join(c for c in self.state.query if c.isalnum() or c in (' ', '-', '_')).rstrip()
        query_safe = query_safe.replace(' ', '_')[:30]
        
        filename = f"deep_search_report_{query_safe}_{timestamp}.md"
        filepath = os.path.join(self.config.output_dir, filename)
        
        # 保存报告
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        logger.info(f"报告已保存到: {filepath}")
        
        # 保存状态（如果配置允许）
        if self.config.save_intermediate_states:
            state_filename = f"state_{query_safe}_{timestamp}.json"
            state_filepath = os.path.join(self.config.output_dir, state_filename)
            self.state.save_to_file(state_filepath)
            logger.info(f"状态已保存到: {state_filepath}")
    
    def get_progress_summary(self) -> Dict[str, Any]:
        """获取进度摘要"""
        return self.state.get_progress_summary()
    
    def load_state(self, filepath: str):
        """从文件加载状态"""
        self.state = State.load_from_file(filepath)
        logger.info(f"状态已从 {filepath} 加载")
    
    def save_state(self, filepath: str):
        """保存状态到文件"""
        self.state.save_to_file(filepath)
        logger.info(f"状态已保存到 {filepath}")


def create_agent(config_file: Optional[str] = None) -> DeepSearchAgent:
    """
    创建Deep Search Agent实例的便捷函数
    
    Args:
        config_file: 配置文件路径
        
    Returns:
        DeepSearchAgent实例
    """
    config = load_config(config_file)
    return DeepSearchAgent(config)
