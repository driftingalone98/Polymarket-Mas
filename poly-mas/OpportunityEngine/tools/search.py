"""
专为 AI Agent 设计的Polymarket机会检测工具集 (PolymarketAgency)

版本: 2.0
最后更新: 2025-12-23

此脚本将复杂的Polymarket市场数据分析功能封装成一系列目标明确、参数清晰的独立工具，
专为AI Agent调用而设计。Agent只需根据任务意图选择合适的机会检测工具，
无需理解复杂的市场数据和套利计算逻辑。

主要工具:
- 感知层: search_events, get_markets, get_market_prices, get_order_book
- 计算层: calculate_implied_probability, calculate_expected_return, calculate_correlation
- 聚合层: detect_probability_arbitrage, detect_liquidity_arbitrage, detect_cross_market_arbitrage, detect_efficiency_arbitrage, detect_temporal_arbitrage, assess_execution_risk

使用真实数据库数据（PostgreSQL）
"""

import os
import sys
import json
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import statistics

# 导入数据库客户端
from .polymarket_db import PolymarketPostgreSQLDB, get_polymarket_db

# 导入机会计算工具类
try:
    from .opportunity_calculators import (
        PriceCalculator,
        LiquidityCalculator,
        VolatilityCalculator,
        OrderBook,
        OrderBookLevel,
        Trade
    )
    CALCULATORS_AVAILABLE = True
except ImportError:
    CALCULATORS_AVAILABLE = False
    logger.warning("opportunity_calculators不可用，将使用简化计算")

logger = logging.getLogger(__name__)


# --- 数据结构定义 ---

@dataclass
class QueryResult:
    """
    套利机会查询结果（OpportunityEngine专用）

    支持单Event多市场或跨Event多市场的套利机会
    """
    # 基本信息
    type: str                              # 机会类型
    description: str                        # 机会描述

    # 收益与风险
    expected_return: float = 0.0            # 预期收益率
    risk_level: str = "medium"              # 风险等级: low, medium, high

    # 市场信息（可能是多个）
    markets: List[str] = field(default_factory=list)     # 涉及的market_id列表
    events: List[str] = field(default_factory=list)      # 涉及的event_id列表

    # 套利详情（LLM生成报告用）
    calculation: Dict[str, Any] = field(default_factory=dict)  # 价格、概率偏差等计算数据
    time_window: str = ""                   # 时间窗口

    # 详细数据（原始数据）
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict_for_llm(self) -> Dict[str, Any]:
        """转换为传递给LLM的字典格式"""
        return {
            "title": self.description,
            "content": self._format_content(),
            "expected_return": f"{self.expected_return:.2%}",
            "risk_level": self.risk_level,
            "markets": self.markets,
            "events": self.events,
            "calculation": self.calculation,
            "time_window": self.time_window,
            # 添加原始数据，让LLM能看到完整的Market信息
            "details": self.details
        }

    def _format_content(self) -> str:
        """格式化内容为文本"""
        parts = [
            f"机会类型: {self.type}",
            f"预期收益: {self.expected_return:.2%}",
            f"风险等级: {self.risk_level}",
        ]

        if self.markets:
            parts.append(f"涉及市场: {', '.join(self.markets)}")

        if self.events:
            parts.append(f"涉及事件: {', '.join(self.events)}")

        if self.calculation:
            parts.append(f"计算详情: {json.dumps(self.calculation, ensure_ascii=False)}")

        if self.time_window:
            parts.append(f"时间窗口: {self.time_window}")

        return "\n".join(parts)


@dataclass
class PolymarketResponse:
    """封装工具的完整返回结果"""
    tool_name: str
    parameters: Dict[str, Any]
    results: List[QueryResult] = field(default_factory=list)
    results_count: int = 0
    error_message: Optional[str] = None

    # 为了兼容性，添加total_count属性
    @property
    def total_count(self) -> int:
        """向后兼容的total_count属性"""
        return self.results_count


# --- PolymarketAgency 主类 ---

class PolymarketAgency:
    """
    Polymarket市场机会检测专用数据源

    为OpportunityEngine提供统一的机会检测接口
    使用真实PostgreSQL数据库
    """

    def __init__(self, db_client: Optional[PolymarketPostgreSQLDB] = None):
        """
        初始化PolymarketAgency

        Args:
            db_client: 数据库客户端实例，如果为None则创建新实例
        """
        try:
            self.db = db_client or get_polymarket_db()

            # 测试数据库连接
            if self.db.test_connection():
                logger.info("✅ PolymarketAgency数据库连接成功")
                self.initialized = True
            else:
                logger.warning("⚠️ 数据库连接测试失败")
                self.initialized = False

            # 初始化计算器类（如果可用）
            if CALCULATORS_AVAILABLE:
                self.price_calculator = PriceCalculator()
                self.liquidity_calculator = LiquidityCalculator()
                self.volatility_calculator = VolatilityCalculator()
                logger.info("✅ 机会计算器类初始化成功")
            else:
                self.price_calculator = None
                self.liquidity_calculator = None
                self.volatility_calculator = None
                logger.warning("⚠️ 机会计算器类不可用")

        except Exception as e:
            logger.error(f"❌ PolymarketAgency初始化失败: {e}")
            self.db = None
            self.initialized = False
            self.price_calculator = None
            self.liquidity_calculator = None
            self.volatility_calculator = None

    # ========== 聚合层工具 ==========

    def detect_probability_arbitrage(
        self,
        query: str,
        limit: int = 10
    ) -> PolymarketResponse:
        """
        检测概率套利机会（Yes/No价格偏离）

        Args:
            query: 查询描述
            limit: 结果数量限制

        Returns:
            PolymarketResponse: 概率套利检测结果
        """
        start_time = datetime.now()
        results = []

        try:
            if not self.initialized:
                return self._error_response("detect_probability_arbitrage", "数据库未初始化", {"query": query, "limit": limit})

            # 获取Yes/No套利机会
            opportunities = self.db.get_yes_no_arbitrage(min_profit=0.02, limit=limit)

            for opp in opportunities:
                # 风险等级评估
                profit_margin = opp.get('profit_margin', 0)
                if profit_margin > 0.05:
                    risk_level = "low"
                elif profit_margin > 0.03:
                    risk_level = "medium"
                else:
                    risk_level = "high"

                result = QueryResult(
                    type="probability_arbitrage",
                    description=f"市场 {opp['condition_id']} Yes/No套利: {opp['question'][:50]}...",
                    expected_return=opp.get('expected_return', 0.0),
                    risk_level=risk_level,
                    markets=[opp['condition_id']],
                    calculation={
                        "yes_price": opp['yes_price'],
                        "no_price": opp['no_price'],
                        "total_implied": opp['total_implied'],
                        "profit_margin": opp['profit_margin']
                    },
                    details=opp
                )
                results.append(result)

        except Exception as e:
            logger.error(f"概率套利检测出错: {e}")
            return self._error_response("detect_probability_arbitrage", str(e), {"query": query, "limit": limit})

        execution_time = (datetime.now() - start_time).total_seconds()

        return PolymarketResponse(
            tool_name="detect_probability_arbitrage",
            parameters={"query": query, "limit": limit},
            results=results,
            results_count=len(results)
        )

    def detect_cross_market_arbitrage(self, query: str, limit: int = 5) -> PolymarketResponse:
        """
        检测跨市场套利机会（跨Event、跨代币复杂套利）

        Args:
            query: 查询描述
            limit: 结果数量限制

        Returns:
            PolymarketResponse: 跨市场套利检测结果
        """
        start_time = datetime.now()
        results = []

        try:
            if not self.initialized:
                return self._error_response("detect_cross_market_arbitrage", "数据库未初始化", {"query": query, "limit": limit})

            # 跨市场套利需要更复杂的分析
            # 这里简化实现：查找相同关键词的市场
            active_markets = self.db.get_active_markets(limit=limit * 2)

            # 简单的关键词匹配找相似市场
            query_lower = query.lower()
            related_markets = [m for m in active_markets if query_lower in m['question'].lower()]

            if len(related_markets) >= 2:
                # 取前两个相关市场
                m1, m2 = related_markets[0], related_markets[1]

                # 计算价格差异
                yes_price1 = m1.get('yes_price', 0.5)
                yes_price2 = m2.get('yes_price', 0.5)

                if yes_price1 and yes_price2:
                    price_diff = abs(yes_price1 - yes_price2)
                    expected_return = price_diff / max(yes_price1, yes_price2)

                    if expected_return > 0.02:  # 2%以上差异才算机会
                        result = QueryResult(
                            type="cross_market_arbitrage",
                            description=f"跨市场套利: {m1['question'][:40]}... vs {m2['question'][:40]}...",
                            expected_return=expected_return,
                            risk_level="medium",
                            markets=[m1['condition_id'], m2['condition_id']],
                            calculation={
                                "market1_price": yes_price1,
                                "market2_price": yes_price2,
                                "price_difference": price_diff
                            },
                            time_window="48h",
                            details={"market1": m1, "market2": m2}
                        )
                        results.append(result)

        except Exception as e:
            logger.error(f"跨市场套利检测出错: {e}")
            return self._error_response("detect_cross_market_arbitrage", str(e), {"query": query, "limit": limit})

        execution_time = (datetime.now() - start_time).total_seconds()

        return PolymarketResponse(
            tool_name="detect_cross_market_arbitrage",
            parameters={"query": query, "limit": limit},
            results=results,
            results_count=len(results)
        )

    def detect_liquidity_arbitrage(self, query: str, limit: int = 5) -> PolymarketResponse:
        """
        检测流动性套利机会

        Args:
            query: 查询描述
            limit: 结果数量限制

        Returns:
            PolymarketResponse: 流动性套利检测结果
        """
        start_time = datetime.now()
        results = []

        try:
            if not self.initialized:
                return self._error_response("detect_liquidity_arbitrage", "数据库未初始化", {"query": query, "limit": limit})

            # 获取流动性机会
            opportunities = self.db.get_liquidity_arbitrage(max_tokens=2, limit=limit)

            for opp in opportunities:
                result = QueryResult(
                    type="liquidity_arbitrage",
                    description=f"流动性机会: {opp['question'][:50]}... (数据点: {opp['data_points']})",
                    expected_return=opp.get('expected_return', 0.0),
                    risk_level="medium",
                    markets=[opp['condition_id']],
                    calculation={
                        "data_points": opp['data_points'],
                        "liquidity_score": opp['liquidity_score'],
                        "price_volatility": opp['price_volatility']
                    },
                    time_window=f"{opp.get('hours_to_end', 0):.0f}h",
                    details=opp
                )
                results.append(result)

        except Exception as e:
            logger.error(f"流动性套利检测出错: {e}")
            return self._error_response("detect_liquidity_arbitrage", str(e), {"query": query, "limit": limit})

        execution_time = (datetime.now() - start_time).total_seconds()

        return PolymarketResponse(
            tool_name="detect_liquidity_arbitrage",
            parameters={"query": query, "limit": limit},
            results=results,
            results_count=len(results)
        )

    def detect_efficiency_arbitrage(self, query: str, limit: int = 5) -> PolymarketResponse:
        """
        检测效率套利机会

        Args:
            query: 查询描述
            limit: 结果数量限制

        Returns:
            PolymarketResponse: 效率套利检测结果
        """
        start_time = datetime.now()
        results = []

        try:
            if not self.initialized:
                return self._error_response("detect_efficiency_arbitrage", "数据库未初始化", {"query": query, "limit": limit})

            # 获取效率偏差机会
            opportunities = self.db.get_inefficiency_arbitrage(limit=limit)

            for opp in opportunities:
                result = QueryResult(
                    type="efficiency_arbitrage",
                    description=f"效率套利: {opp['question'][:50]}...",
                    expected_return=opp.get('expected_return', 0.0),
                    risk_level="medium",
                    markets=[opp['condition_id']],
                    calculation={
                        "current_price": opp.get('current_price', 0),
                        "avg_price": opp.get('avg_price', 0),
                    },
                    time_window="48h",
                    details=opp
                )
                results.append(result)

        except Exception as e:
            logger.error(f"效率套利检测出错: {e}")
            return self._error_response("detect_efficiency_arbitrage", str(e), {"query": query, "limit": limit})

        execution_time = (datetime.now() - start_time).total_seconds()

        return PolymarketResponse(
            tool_name="detect_efficiency_arbitrage",
            parameters={"query": query, "limit": limit},
            results=results,
            results_count=len(results)
        )

    def detect_temporal_arbitrage(self, query: str, limit: int = 5) -> PolymarketResponse:
        """
        检测时间套利机会

        Args:
            query: 查询描述
            limit: 结果数量限制

        Returns:
            PolymarketResponse: 时间套利检测结果
        """
        start_time = datetime.now()
        results = []

        try:
            if not self.initialized:
                return self._error_response("detect_temporal_arbitrage", "数据库未初始化", {"query": query, "limit": limit})

            # 时间套利：分析价格趋势
            # 获取活跃市场
            active_markets = self.db.get_active_markets(limit=limit)

            for market in active_markets:
                condition_id = market['condition_id']
                # 使用在线API获取价格历史（48小时）
                price_histories = self.db.fetch_price_history_by_condition(condition_id, hours=48)

                # 合并所有tokens的价格历史
                all_prices = []
                for token_id, history in price_histories.items():
                    all_prices.extend(history)

                # 按时间戳排序（最新的在前）
                all_prices.sort(key=lambda x: x.get('timestamp', 0), reverse=True)

                if len(all_prices) >= 20:
                    # 计算价格趋势
                    recent_prices = [p['price'] for p in all_prices[:20]]
                    older_prices = [p['price'] for p in all_prices[20:40]] if len(all_prices) >= 40 else []

                    if older_prices:
                        recent_avg = statistics.mean(recent_prices)
                        older_avg = statistics.mean(older_prices)
                        trend = (recent_avg - older_avg) / older_avg if older_avg > 0 else 0

                        # 计算价格波动率（用于风险评估）
                        all_prices_for_vol = recent_prices + older_prices
                        if len(all_prices_for_vol) > 1:
                            price_std = statistics.stdev(all_prices_for_vol)
                            price_mean = statistics.mean(all_prices_for_vol)
                            volatility = (price_std / price_mean) if price_mean > 0 else 0
                        else:
                            volatility = 0

                        # 动态风险调整系数：波动率越高，可捕获收益越低
                        # 基础系数0.5，根据波动率调整
                        risk_adjustment = max(0.3, min(0.7, 0.5 - (volatility * 0.5)))

                        if abs(trend) > 0.1:  # 10%以上趋势
                            result = QueryResult(
                                type="temporal_arbitrage",
                                description=f"时间套利: {market['question'][:50]}... (趋势: {trend:+.1%})",
                                expected_return=abs(trend) * risk_adjustment,
                                risk_level="high" if volatility > 0.15 else "medium" if volatility > 0.08 else "low",
                                markets=[condition_id],
                                calculation={
                                    "recent_avg": recent_avg,
                                    "older_avg": older_avg,
                                    "trend": trend,
                                    "volatility": volatility,
                                    "risk_adjustment": risk_adjustment
                                },
                                time_window="48h",
                                details=market
                            )
                            results.append(result)

        except Exception as e:
            logger.error(f"时间套利检测出错: {e}")
            return self._error_response("detect_temporal_arbitrage", str(e), {"query": query, "limit": limit})

        execution_time = (datetime.now() - start_time).total_seconds()

        return PolymarketResponse(
            tool_name="detect_temporal_arbitrage",
            parameters={"query": query, "limit": limit},
            results=results,
            results_count=len(results)
        )

    def assess_execution_risk(self, query: str, market_ids: List[str] = None, **kwargs) -> PolymarketResponse:
        """
        评估执行风险（聚合层工具）

        基于真实市场数据评估执行风险，包括：
        - 流动性风险：订单簿深度和买卖价差
        - 价格波动风险：价格历史波动率
        - 执行时机风险：市场活跃度和价格滑点

        Args:
            query: 查询描述
            market_ids: 市场ID列表（condition_id）
            **kwargs: 其他参数

        Returns:
            PolymarketResponse: 执行风险评估结果
        """
        start_time = datetime.now()
        results = []

        try:
            # 如果没有提供market_ids，返回错误
            if not market_ids:
                return self._error_response(
                    "assess_execution_risk",
                    "缺少必需参数 market_ids - 请提供要评估的市场ID列表",
                    {"query": query, "market_ids": market_ids}
                )

            # 对每个市场进行风险评估
            for market_id in market_ids[:1]:  # 目前只评估第一个市场
                try:
                    # 1. 获取订单簿数据（评估流动性）
                    order_books = self.db.fetch_order_book_by_condition(market_id)
                    liquidity_metrics = self._calculate_liquidity_metrics(order_books)

                    # 2. 获取价格历史（评估波动性）
                    price_histories = self.db.fetch_price_history_by_condition(market_id, hours=24)
                    volatility_metrics = self._calculate_volatility_metrics(price_histories)

                    # 3. 计算综合风险指标
                    risk_factors = []
                    recommendations = []
                    overall_risk_score = 0.0

                    # 流动性风险评估
                    if liquidity_metrics['avg_spread'] > 0.05:
                        risk_factors.append(f"高买卖价差 ({liquidity_metrics['avg_spread']:.2%}) - 流动性不足")
                        recommendations.append("考虑分批执行以减少价格冲击")
                        overall_risk_score += 0.3
                    elif liquidity_metrics['avg_spread'] > 0.03:
                        risk_factors.append(f"中等买卖价差 ({liquidity_metrics['avg_spread']:.2%})")
                        recommendations.append("监控订单簿深度变化")
                        overall_risk_score += 0.15

                    if liquidity_metrics['total_depth'] < 1000:
                        risk_factors.append(f"低订单簿深度 (${liquidity_metrics['total_depth']:.2f}) - 大单执行困难")
                        recommendations.append("使用限价单逐步建仓")
                        overall_risk_score += 0.25
                    elif liquidity_metrics['total_depth'] < 5000:
                        risk_factors.append(f"中等订单簿深度 (${liquidity_metrics['total_depth']:.2f})")
                        overall_risk_score += 0.1

                    # 价格波动风险评估
                    if volatility_metrics['volatility'] > 0.15:
                        risk_factors.append(f"高价格波动率 ({volatility_metrics['volatility']:.2%}) - 价格不稳定")
                        recommendations.append("设置动态止损以控制下行风险")
                        overall_risk_score += 0.25
                    elif volatility_metrics['volatility'] > 0.08:
                        risk_factors.append(f"中等价格波动率 ({volatility_metrics['volatility']:.2%})")
                        recommendations.append("密切关注价格走势")
                        overall_risk_score += 0.1

                    # 执行时机风险（基于数据点数量评估市场活跃度）
                    if volatility_metrics['data_points'] < 10:
                        risk_factors.append(f"低市场活跃度 (仅{volatility_metrics['data_points']}个数据点) - 执行时机差")
                        recommendations.append("等待市场活跃度提升再执行")
                        overall_risk_score += 0.2

                    # 如果没有明显风险因子
                    if not risk_factors:
                        risk_factors.append("市场流动性充足，价格波动稳定")
                        recommendations.append("可以选择合适时机直接执行")

                    # 确定风险等级
                    if overall_risk_score >= 0.6:
                        risk_level = "high"
                    elif overall_risk_score >= 0.3:
                        risk_level = "medium"
                    else:
                        risk_level = "low"

                    result = QueryResult(
                        type="risk_execution",
                        description=f"市场 {market_id[:16]}... 执行风险评估",
                        expected_return=0.0,  # 风险评估不提供收益预测
                        risk_level=risk_level,
                        calculation={
                            "liquidity_metrics": liquidity_metrics,
                            "volatility_metrics": volatility_metrics,
                            "overall_risk_score": round(overall_risk_score, 3)
                        },
                        details={
                            "risk_factors": risk_factors,
                            "recommendations": recommendations,
                            "market_id": market_id
                        }
                    )
                    results.append(result)

                except Exception as e:
                    logger.error(f"评估市场 {market_id[:16]}... 执行风险失败: {e}")
                    continue

        except Exception as e:
            logger.error(f"执行风险评估出错: {e}")
            return self._error_response("assess_execution_risk", str(e), {"query": query, "market_ids": market_ids})

        execution_time = (datetime.now() - start_time).total_seconds()

        return PolymarketResponse(
            tool_name="assess_execution_risk",
            parameters={"query": query, "market_ids": market_ids},
            results=results,
            results_count=len(results)
        )

    def _calculate_liquidity_metrics(self, order_books: Dict[str, Dict]) -> Dict[str, Any]:
        """
        计算流动性指标

        Args:
            order_books: {token_id: orderbook_data} 字典

        Returns:
            包含流动性指标的字典
        """
        total_spread = 0.0
        total_depth = 0.0
        spread_count = 0

        for token_id, orderbook in order_books.items():
            if orderbook.get('error'):
                continue

            bids = orderbook.get('bids', [])
            asks = orderbook.get('asks', [])

            if bids and asks:
                best_bid = bids[0].get('price', 0)
                best_ask = asks[0].get('price', 0)

                if best_bid > 0 and best_ask > 0:
                    spread = (best_ask - best_bid) / best_ask
                    total_spread += spread
                    spread_count += 1

                    # 计算订单簿深度（前3档的总金额）
                    for i, level in enumerate(bids[:3]):
                        total_depth += level.get('price', 0) * level.get('size', 0)
                    for i, level in enumerate(asks[:3]):
                        total_depth += level.get('price', 0) * level.get('size', 0)

        return {
            'avg_spread': total_spread / spread_count if spread_count > 0 else 0.0,
            'total_depth': total_depth,
            'markets_analyzed': len(order_books)
        }

    def _calculate_volatility_metrics(self, price_histories: Dict[str, List[Dict]]) -> Dict[str, Any]:
        """
        计算价格波动性指标

        Args:
            price_histories: {token_id: price_history_list} 字典

        Returns:
            包含波动性指标的字典
        """
        all_prices = []
        total_volatility = 0.0
        volatility_count = 0

        for token_id, history in price_histories.items():
            if not history:
                continue

            prices = [p.get('price', 0) for p in history if p.get('price', 0) > 0]
            if len(prices) >= 2:
                all_prices.extend(prices)

                # 计算该token的波动率（标准差 / 均值）
                if len(prices) > 1:
                    price_std = statistics.stdev(prices)
                    price_mean = statistics.mean(prices)
                    if price_mean > 0:
                        token_volatility = price_std / price_mean
                        total_volatility += token_volatility
                        volatility_count += 1

        return {
            'volatility': total_volatility / volatility_count if volatility_count > 0 else 0.0,
            'data_points': len(all_prices),
            'tokens_analyzed': len(price_histories)
        }

    # ========== 感知层工具 ==========

    def search_events(self, query: str, **kwargs) -> PolymarketResponse:
        """
        搜索Event（感知层工具）

        Args:
            query: 搜索关键词，如 "NBA"
            **kwargs: category, date_range, limit等参数

        Returns:
            PolymarketResponse: 包含匹配的Event列表
        """
        start_time = datetime.now()
        results = []
        limit_val = kwargs.get('limit', 10)
        limit = int(limit_val) if limit_val and str(limit_val).strip() else 10

        try:
            if not self.initialized:
                return self._error_response("search_events", "数据库未初始化", {"query": query, "limit": limit})

            # 搜索事件
            events = self.db.search_events(query, limit=limit)

            for event in events:
                # 使用event的实际时间（end_date或start_date）
                event_time = None
                if event.get('end_date'):
                    try:
                        event_time = datetime.fromisoformat(event['end_date'].replace('Z', '+00:00'))
                    except:
                        pass
                if not event_time and event.get('start_date'):
                    try:
                        event_time = datetime.fromisoformat(event['start_date'].replace('Z', '+00:00'))
                    except:
                        pass

                result = QueryResult(
                    type="event",
                    description=f"Event: {event['title']}",
                    details=event,
                    events=[event['event_id']],
                    timestamp=event_time or datetime.now()
                )
                results.append(result)

        except Exception as e:
            logger.error(f"搜索Events出错: {e}")
            return self._error_response("search_events", str(e), {"query": query, "limit": limit})

        return PolymarketResponse(
            tool_name="search_events",
            parameters={"query": query, "limit": limit},
            results=results,
            results_count=len(results)
        )

    def get_markets(self, query: str, **kwargs) -> PolymarketResponse:
        """
        获取Market列表（感知层工具）

        Args:
            query: Event ID或描述
            **kwargs: event_id, limit等参数

        Returns:
            PolymarketResponse: 包含指定Event下的Market列表
        """
        start_time = datetime.now()
        results = []
        limit_val = kwargs.get('limit', 10)
        limit = int(limit_val) if limit_val and str(limit_val).strip() else 10
        event_id = kwargs.get('event_id', query)

        try:
            if not self.initialized:
                return self._error_response("get_markets", "数据库未初始化", {"event_id": event_id, "limit": limit})

            # 获取市场列表
            markets = self.db.get_markets_by_event(event_id, limit=limit)

            for market in markets:
                # 使用market的实际时间（end_date）
                market_time = None
                if market.get('end_date'):
                    try:
                        market_time = datetime.fromisoformat(market['end_date'].replace('Z', '+00:00'))
                    except:
                        pass

                result = QueryResult(
                    type="market",
                    description=f"Market: {market['question']}",
                    details=market,
                    markets=[market['condition_id']],
                    events=[event_id],
                    timestamp=market_time or datetime.now()
                )
                results.append(result)

        except Exception as e:
            logger.error(f"获取Markets出错: {e}")
            return self._error_response("get_markets", str(e), {"event_id": event_id, "limit": limit})

        return PolymarketResponse(
            tool_name="get_markets",
            parameters={"event_id": event_id, "limit": limit},
            results=results,
            results_count=len(results)
        )

    def get_market_prices(self, query: str, **kwargs) -> PolymarketResponse:
        """
        获取实时价格（感知层工具）

        Args:
            query: 描述或Market ID
            **kwargs: market_ids等参数

        Returns:
            PolymarketResponse: 包含Market的实时价格数据
        """
        start_time = datetime.now()
        results = []

        try:
            if not self.initialized:
                return self._error_response("get_market_prices", "数据库未初始化", kwargs)

            market_ids = kwargs.get('market_ids', [])

            if isinstance(market_ids, str):
                market_ids = [market_ids]

            # 使用在线API获取实时市场价格
            if market_ids:
                prices_dict = self.db.get_market_prices_from_api(condition_ids=market_ids)
            else:
                # 如果没有指定market_ids，从活跃市场获取
                active_markets = self.db.get_active_markets(limit=int(kwargs.get('limit', 10)))
                market_ids = [m['condition_id'] for m in active_markets]
                prices_dict = self.db.get_market_prices_from_api(condition_ids=market_ids)

            for condition_id, prices in prices_dict.items():
                result = QueryResult(
                    type="price",
                    description=f"Market {condition_id}: {prices}",
                    details={
                        "condition_id": condition_id,
                        "prices": prices,
                        "data_source": "online_api"
                    },
                    markets=[condition_id]
                )
                results.append(result)

        except Exception as e:
            logger.error(f"获取Market价格出错: {e}")
            return self._error_response("get_market_prices", str(e), kwargs)

        return PolymarketResponse(
            tool_name="get_market_prices",
            parameters=kwargs,
            results=results,
            results_count=len(results)
        )

    def get_order_book(self, query: str, **kwargs) -> PolymarketResponse:
        """
        获取订单簿深度（感知层工具）

        Args:
            query: Market ID (condition_id)
            **kwargs: market_id, depth等参数

        Returns:
            PolymarketResponse: 包含订单簿数据
        """
        start_time = datetime.now()
        results = []
        market_id = kwargs.get('market_id', query)
        depth_val = kwargs.get('depth', 10)
        depth = int(depth_val) if depth_val and str(depth_val).strip() else 10

        try:
            if not self.initialized:
                return self._error_response("get_order_book", "数据库未初始化", {"market_id": market_id, "depth": depth})

            # 先尝试从数据库获取tokens，然后使用在线API获取订单簿
            tokens = self.db.get_tokens_by_condition(market_id)

            if not tokens:
                # 如果没有tokens，使用数据库方法（可能为空）
                order_book = self.db.get_order_book_data(market_id, depth=depth)
                if order_book:
                    bids = order_book.get('bids', [])[:depth]
                    asks = order_book.get('asks', [])[:depth]
                else:
                    bids = []
                    asks = []
            else:
                # 使用在线API获取每个token的订单簿
                order_books = self.db.fetch_order_book_by_condition(market_id)

                # 合并所有订单簿数据
                bids = []
                asks = []

                for token_id, orderbook in order_books.items():
                    token_bids = orderbook.get('bids', [])[:depth]
                    token_asks = orderbook.get('asks', [])[:depth]

                    bids.extend(token_bids)
                    asks.extend(token_asks)

                # 按价格排序
                bids.sort(key=lambda x: x.get('price', 0), reverse=True)
                asks.sort(key=lambda x: x.get('price', 0))
                bids = bids[:depth]
                asks = asks[:depth]

            # 计算价差
            spread = 0.0
            if bids and asks:
                best_bid = bids[0].get('price', 0) if bids else 0
                best_ask = asks[0].get('price', 0) if asks else 0
                spread = best_ask - best_bid

            # 格式化结果
            order_book_data = {
                'market_id': market_id,
                'bids': bids[:depth],
                'asks': asks[:depth],
                'spread': spread,
                'data_source': 'online_api' if tokens else 'database'
            }

            result = QueryResult(
                type="order_book",
                description=f"Market {market_id} 订单簿: 买价{len(bids)}档, 卖价{len(asks)}档, 价差={spread:.3f}",
                details=order_book_data,
                markets=[market_id]
            )
            results.append(result)

        except Exception as e:
            logger.error(f"获取订单簿出错: {e}")
            return self._error_response("get_order_book", str(e), {"market_id": market_id, "depth": depth})

        return PolymarketResponse(
            tool_name="get_order_book",
            parameters={"market_id": market_id, "depth": depth},
            results=results,
            results_count=len(results)
        )

    # ========== 计算层工具 ==========

    def calculate_implied_probability(self, query: str, **kwargs) -> PolymarketResponse:
        """
        计算隐含概率（计算层工具）

        Args:
            query: 描述
            **kwargs: yes_price, no_price等参数

        Returns:
            PolymarketResponse: 包含概率计算结果
        """
        start_time = datetime.now()
        results = []

        try:
            # 如果没有提供价格参数，返回错误
            yes_val = kwargs.get('yes_price')
            no_val = kwargs.get('no_price')

            if not yes_val or not no_val:
                return self._error_response(
                    "calculate_implied_probability",
                    "缺少必需参数 yes_price 和 no_price - 请提供市场价格",
                    kwargs
                )

            yes_price = float(yes_val)
            no_price = float(no_val)

            # 验证价格范围
            if not (0 <= yes_price <= 1) or not (0 <= no_price <= 1):
                return self._error_response(
                    "calculate_implied_probability",
                    f"价格必须在0-1范围内，收到 yes_price={yes_price}, no_price={no_price}",
                    kwargs
                )

            # 计算隐含概率
            yes_implied = yes_price
            no_implied = 1 - no_price
            total_prob = yes_implied + no_implied
            arbitrage = total_prob < 1.0 or total_prob > 1.0

            results.append(QueryResult(
                type="probability_calculation",
                description=f"隐含概率: Yes={yes_implied:.2%}, No={no_implied:.2%}, 总和={total_prob:.2f}",
                expected_return=abs(total_prob - 1.0),
                risk_level="low" if arbitrage else "none",
                calculation={
                    "yes_price": yes_price,
                    "no_price": no_price,
                    "yes_implied_prob": yes_implied,
                    "no_implied_prob": no_implied,
                    "total_prob": total_prob,
                    "arbitrage_opportunity": arbitrage
                }
            ))

        except Exception as e:
            logger.error(f"计算隐含概率出错: {e}")
            return self._error_response("calculate_implied_probability", str(e), kwargs)

        return PolymarketResponse(
            tool_name="calculate_implied_probability",
            parameters=kwargs,
            results=results,
            results_count=len(results)
        )

    def calculate_expected_return(self, query: str, **kwargs) -> PolymarketResponse:
        """
        计算预期收益（计算层工具）

        Args:
            query: 描述
            **kwargs: yes_price, no_price, arbitrage_type等参数

        Returns:
            PolymarketResponse: 包含收益计算结果
        """
        start_time = datetime.now()
        results = []

        try:
            arbitrage_type = kwargs.get('arbitrage_type', 'probability')
            yes_price_val = kwargs.get('yes_price')
            no_price_val = kwargs.get('no_price')

            if yes_price_val and no_price_val:
                # 基于实际价格计算收益
                yes_price = float(yes_price_val)
                no_price = float(no_price_val)

                total_prob = yes_price + no_price
                if total_prob < 1.0:
                    # Yes/No价格总和<1，存在套利机会
                    expected_return = (1.0 - total_prob) / total_prob
                elif total_prob > 1.0:
                    # Yes/No价格总和>1，存在套利机会
                    expected_return = (total_prob - 1.0) / total_prob
                else:
                    expected_return = 0.0

                risk_level = "low" if expected_return > 0.03 else "medium" if expected_return > 0.01 else "high"

                results.append(QueryResult(
                    type="expected_return",
                    description=f"{arbitrage_type}套利预期收益: {expected_return:.2%}",
                    expected_return=expected_return,
                    risk_level=risk_level,
                    calculation={
                        "arbitrage_type": arbitrage_type,
                        "yes_price": yes_price,
                        "no_price": no_price,
                        "total_prob": total_prob,
                        "expected_return": expected_return,
                        "holding_period": "根据市场到期时间",
                        "annualized_return": f"{expected_return * 365:.2%}" if expected_return > 0 else "0%"
                    },
                    details={
                        "input_prices": {"yes": yes_price, "no": no_price},
                        "calculation_method": "implied_probability_arbitrage"
                    }
                ))
            else:
                # 没有提供价格参数，返回错误提示
                return self._error_response(
                    "calculate_expected_return",
                    "需要提供yes_price和no_price参数来计算预期收益",
                    kwargs
                )

        except Exception as e:
            logger.error(f"计算预期收益出错: {e}")
            return self._error_response("calculate_expected_return", str(e), kwargs)

        return PolymarketResponse(
            tool_name="calculate_expected_return",
            parameters=kwargs,
            results=results,
            results_count=len(results)
        )

    def calculate_correlation(self, query: str, **kwargs) -> PolymarketResponse:
        """
        计算市场相关性（计算层工具）

        Args:
            query: 描述
            **kwargs: market_ids, time_window等参数

        Returns:
            PolymarketResponse: 包含相关性计算结果
        """
        start_time = datetime.now()
        results = []

        try:
            market_ids = kwargs.get('market_ids', [])
            time_window = kwargs.get('time_window', '24h')

            if not market_ids or len(market_ids) < 2:
                return self._error_response(
                    "calculate_correlation",
                    "需要提供至少2个market_ids来计算相关性",
                    kwargs
                )

            if isinstance(market_ids, str):
                market_ids = market_ids.split(',')

            # 获取这两个市场的价格历史并计算相关性
            price_histories = {}
            for market_id in market_ids[:2]:  # 只取前两个
                try:
                    history = self.db.fetch_price_history_by_condition(market_id.strip(), hours=24)
                    if history:
                        # 合并所有tokens的价格
                        all_prices = []
                        for token_id, prices in history.items():
                            all_prices.extend([p['price'] for p in prices])

                        if all_prices:
                            price_histories[market_id] = all_prices
                except Exception as e:
                    logger.warning(f"无法获取市场{market_id}的价格历史: {e}")

            if len(price_histories) >= 2:
                # 计算两个市场的价格相关性
                ids = list(price_histories.keys())
                prices1 = price_histories[ids[0]]
                prices2 = price_histories[ids[1]]

                # 取较短的长度
                min_len = min(len(prices1), len(prices2))
                prices1 = prices1[:min_len]
                prices2 = prices2[:min_len]

                if min_len >= 2:
                    correlation = statistics.correlation(prices1, prices2)

                    # 解释相关性
                    if correlation > 0.7:
                        interpretation = "强正相关"
                    elif correlation > 0.3:
                        interpretation = "弱正相关"
                    elif correlation > -0.3:
                        interpretation = "弱相关"
                    elif correlation > -0.7:
                        interpretation = "弱负相关"
                    else:
                        interpretation = "强负相关"

                    results.append(QueryResult(
                        type="correlation",
                        description=f"市场相关性: {ids[0]} vs {ids[1]} = {correlation:.3f}",
                        calculation={
                            "market_ids": [ids[0], ids[1]],
                            "correlation": round(correlation, 4),
                            "time_window": time_window,
                            "interpretation": interpretation,
                            "data_points": min_len
                        },
                        details={
                            "price_histories_sample": {
                                ids[0]: f"{len(price_histories[ids[0]])} data points",
                                ids[1]: f"{len(price_histories[ids[1]])} data points"
                            },
                            "calculation_method": "pearson_correlation"
                        }
                    ))
                else:
                    return self._error_response(
                        "calculate_correlation",
                        f"价格历史数据不足，无法计算相关性（需要至少2个数据点，实际{min_len}个）",
                        kwargs
                    )
            else:
                return self._error_response(
                    "calculate_correlation",
                    "无法获取足够市场的价格历史数据来计算相关性",
                    kwargs
                )

        except Exception as e:
            logger.error(f"计算相关性出错: {e}")
            return self._error_response("calculate_correlation", str(e), kwargs)

        return PolymarketResponse(
            tool_name="calculate_correlation",
            parameters=kwargs,
            results=results,
            results_count=len(results)
        )

    # ========== 辅助方法 ==========

    def _error_response(self, tool_name: str, error_msg: str, params: Dict[str, Any]) -> PolymarketResponse:
        """创建错误响应"""
        return PolymarketResponse(
            tool_name=tool_name,
            parameters=params,
            results=[],
            results_count=0,
            error_message=error_msg
        )


def print_response_summary(response: PolymarketResponse):
    """打印响应摘要"""
    print(f"工具: {response.tool_name}")
    print(f"参数: {response.parameters}")
    print(f"结果数量: {response.results_count}")

    if response.results:
        print("机会列表:")
        for i, result in enumerate(response.results, 1):
            print(f"  {i}. {result.description}")
            print(f"     预期收益: {result.expected_return:.2%}")
            print(f"     风险等级: {result.risk_level}")
