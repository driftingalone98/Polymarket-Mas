#!/usr/bin/env python3
"""
机会检测计算工具集
实现价格、流动性、波动率等核心计算逻辑
"""

import math
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)

@dataclass
class MarketPrice:
    """市场价格数据结构"""
    token_id: str
    market_id: str
    outcome: str  # 'Yes', 'No', etc.
    price: float
    timestamp: datetime
    volume: float = 0.0

@dataclass
class OrderBookLevel:
    """订单簿档位数据"""
    price: float
    size: float

@dataclass
class OrderBook:
    """订单簿数据结构"""
    token_id: str
    bids: List[OrderBookLevel] = field(default_factory=list)
    asks: List[OrderBookLevel] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class Trade:
    """交易记录数据结构"""
    token_id: str
    side: str  # 'BUY', 'SELL'
    size: float
    price: float
    timestamp: datetime

class PriceCalculator:
    """价格计算工具 - 处理套利机会相关的价格计算"""

    @staticmethod
    def calculate_yes_no_arbitrage(yes_price: float, no_price: float) -> Dict[str, Any]:
        """
        计算Yes/No套利机会

        Args:
            yes_price: Yes选项价格
            no_price: No选项价格

        Returns:
            套利机会分析结果
        """
        try:
            # 理论上 Yes价格 + No价格 = 1.0
            total_price = yes_price + no_price
            arbitrage_profit = 1.0 - total_price

            # 套利收益率
            arbitrage_rate = arbitrage_profit / max(yes_price, no_price, 0.01) if total_price > 0 else 0

            # 风险评估
            risk_level = PriceCalculator._assess_arbitrage_risk(arbitrage_profit, yes_price, no_price)

            return {
                'opportunity_type': 'yes_no_arbitrage',
                'yes_price': yes_price,
                'no_price': no_price,
                'total_price': total_price,
                'arbitrage_profit': arbitrage_profit,
                'arbitrage_rate': arbitrage_rate,
                'is_opportunity': arbitrage_profit > 0.02,  # 2%阈值
                'risk_level': risk_level,
                'recommendation': PriceCalculator._get_arbitrage_recommendation(arbitrage_profit, risk_level)
            }

        except Exception as e:
            logger.error(f"计算Yes/No套利失败: {e}")
            return {'error': str(e), 'opportunity_type': 'yes_no_arbitrage'}

    @staticmethod
    def calculate_market_arbitrage(market1_price: float, market2_price: float,
                                  market1_id: str, market2_id: str) -> Dict[str, Any]:
        """
        计算两个相同市场间的套利机会

        Args:
            market1_price: 市场1价格
            market2_price: 市场2价格
            market1_id: 市场1ID
            market2_id: 市场2ID

        Returns:
            市场间套利分析结果
        """
        try:
            price_diff = abs(market1_price - market2_price)
            avg_price = (market1_price + market2_price) / 2
            price_diff_rate = price_diff / max(avg_price, 0.01)

            # 确定买入卖出方向
            if market1_price < market2_price:
                buy_market, buy_price = market1_id, market1_price
                sell_market, sell_price = market2_id, market2_price
            else:
                buy_market, buy_price = market2_id, market2_price
                sell_market, sell_price = market1_id, market1_price

            expected_profit = (sell_price - buy_price) / buy_price

            return {
                'opportunity_type': 'market_arbitrage',
                'market1': {
                    'id': market1_id,
                    'price': market1_price
                },
                'market2': {
                    'id': market2_id,
                    'price': market2_price
                },
                'price_difference': price_diff,
                'price_difference_rate': price_diff_rate,
                'expected_profit_rate': expected_profit,
                'buy_recommendation': {
                    'market_id': buy_market,
                    'price': buy_price
                },
                'sell_recommendation': {
                    'market_id': sell_market,
                    'price': sell_price
                },
                'is_opportunity': price_diff_rate > 0.05,  # 5%阈值
                'risk_level': PriceCalculator._assess_market_arbitrage_risk(price_diff_rate)
            }

        except Exception as e:
            logger.error(f"计算市场间套利失败: {e}")
            return {'error': str(e), 'opportunity_type': 'market_arbitrage'}

    @staticmethod
    def calculate_fair_price(orderbook: OrderBook, recent_trades: List[Trade]) -> float:
        """
        基于订单簿和近期交易计算公允价格

        Args:
            orderbook: 订单簿数据
            recent_trades: 近期交易记录

        Returns:
            公允价格估算
        """
        try:
            if not recent_trades:
                return 0.0

            # 方法1: 基于近期交易的加权平均价格
            total_volume = sum(trade.size for trade in recent_trades)
            if total_volume > 0:
                trade_weighted_price = sum(trade.price * trade.size for trade in recent_trades) / total_volume
            else:
                trade_weighted_price = 0.0

            # 方法2: 基于订单簿中点
            if orderbook.bids and orderbook.asks:
                best_bid = max(bid.price for bid in orderbook.bids)
                best_ask = min(ask.price for ask in orderbook.asks)
                orderbook_midpoint = (best_bid + best_ask) / 2
            else:
                orderbook_midpoint = 0.0

            # 综合两种方法
            if trade_weighted_price > 0 and orderbook_midpoint > 0:
                # 给交易数据更高权重（60%），订单簿中点40%
                fair_price = trade_weighted_price * 0.6 + orderbook_midpoint * 0.4
            elif trade_weighted_price > 0:
                fair_price = trade_weighted_price
            elif orderbook_midpoint > 0:
                fair_price = orderbook_midpoint
            else:
                fair_price = 0.0

            return fair_price

        except Exception as e:
            logger.error(f"计算公允价格失败: {e}")
            return 0.0

    @staticmethod
    def _assess_arbitrage_risk(arbitrage_profit: float, yes_price: float, no_price: float) -> str:
        """评估套利风险等级"""
        if arbitrage_profit > 0.1:
            return "high"
        elif arbitrage_profit > 0.05:
            return "medium"
        elif arbitrage_profit > 0.02:
            return "low"
        else:
            return "none"

    @staticmethod
    def _assess_market_arbitrage_risk(price_diff_rate: float) -> str:
        """评估市场间套利风险"""
        if price_diff_rate > 0.15:
            return "high"
        elif price_diff_rate > 0.08:
            return "medium"
        elif price_diff_rate > 0.05:
            return "low"
        else:
            return "none"

    @staticmethod
    def _get_arbitrage_recommendation(arbitrage_profit: float, risk_level: str) -> str:
        """获取套利操作建议"""
        if arbitrage_profit < 0.02:
            return "无套利机会"
        elif risk_level == "high":
            return "高收益高风险，建议谨慎操作"
        elif risk_level == "medium":
            return "中等收益风险，可以考虑"
        elif risk_level == "low":
            return "低风险收益，建议执行"
        else:
            return "数据不足，无法评估"

class LiquidityCalculator:
    """流动性计算工具 - 分析市场深度和流动性机会"""

    @staticmethod
    def calculate_market_depth(orderbook: OrderBook, depth_levels: int = 5) -> Dict[str, float]:
        """
        计算市场深度

        Args:
            orderbook: 订单簿数据
            depth_levels: 考虑的档位数量

        Returns:
            市场深度分析结果
        """
        try:
            # 计算买盘深度
            bid_depth = sum(bid.size for bid in orderbook.bids[:depth_levels])
            bid_value = sum(bid.price * bid.size for bid in orderbook.bids[:depth_levels])

            # 计算卖盘深度
            ask_depth = sum(ask.size for ask in orderbook.asks[:depth_levels])
            ask_value = sum(ask.price * ask.size for ask in orderbook.asks[:depth_levels])

            # 总深度和加权平均价格
            total_depth = bid_depth + ask_depth
            total_value = bid_value + ask_value

            # 买卖不平衡度
            imbalance = abs(bid_depth - ask_depth) / max(total_depth, 1)

            return {
                'bid_depth': bid_depth,
                'ask_depth': ask_depth,
                'total_depth': total_depth,
                'bid_value': bid_value,
                'ask_value': ask_value,
                'total_value': total_value,
                'imbalance_ratio': imbalance,
                'depth_levels_used': depth_levels
            }

        except Exception as e:
            logger.error(f"计算市场深度失败: {e}")
            return {'error': str(e)}

    @staticmethod
    def calculate_liquidity_premium(open_interest: float, volume_24h: float,
                                  current_price: float, fair_price: float) -> Dict[str, Any]:
        """
        计算流动性溢价

        Args:
            open_interest: 未平仓合约价值
            volume_24h: 24小时交易量
            current_price: 当前价格
            fair_price: 公允价格

        Returns:
            流动性溢价分析结果
        """
        try:
            # 价格偏差
            price_deviation = (fair_price - current_price) / max(current_price, 0.01) if current_price > 0 else 0

            # 流动性比率 (OI / Volume)
            liquidity_ratio = open_interest / max(volume_24h, 1)

            # 流动性溢价估算
            # 假设：高OI/Volume比率 + 价格偏差 = 流动性不足导致的溢价
            liquidity_premium = price_deviation * min(liquidity_ratio / 10, 1.0)  # 限制最大影响

            # 流动性等级评估
            liquidity_grade = LiquidityCalculator._assess_liquidity_grade(open_interest, volume_24h)

            return {
                'open_interest': open_interest,
                'volume_24h': volume_24h,
                'current_price': current_price,
                'fair_price': fair_price,
                'price_deviation': price_deviation,
                'liquidity_ratio': liquidity_ratio,
                'liquidity_premium': liquidity_premium,
                'liquidity_grade': liquidity_grade,
                'is_liquidity_opportunity': abs(liquidity_premium) > 0.05,  # 5%阈值
                'expected_return': abs(liquidity_premium) if abs(liquidity_premium) > 0.05 else 0
            }

        except Exception as e:
            logger.error(f"计算流动性溢价失败: {e}")
            return {'error': str(e)}

    @staticmethod
    def calculate_time_decay(hours_to_settlement: float, base_return: float) -> Dict[str, Any]:
        """
        计算时间衰减后的预期收益

        Args:
            hours_to_settlement: 距离结算的小时数
            base_return: 基础预期收益

        Returns:
            时间衰减分析结果
        """
        try:
            # 时间衰减因子（指数衰减）
            # 假设72小时内线性衰减，之后加速衰减
            if hours_to_settlement <= 72:
                decay_factor = max(0, 1 - (hours_to_settlement / 72))
            else:
                decay_factor = max(0, 0.1 * math.exp(-(hours_to_settlement - 72) / 48))

            # 时间衰减后的收益
            time_adjusted_return = base_return * decay_factor

            # 时间风险等级
            time_risk = LiquidityCalculator._assess_time_risk(hours_to_settlement)

            return {
                'hours_to_settlement': hours_to_settlement,
                'base_return': base_return,
                'decay_factor': decay_factor,
                'time_adjusted_return': time_adjusted_return,
                'time_risk_level': time_risk,
                'urgency_level': 'high' if hours_to_settlement < 24 else 'medium' if hours_to_settlement < 72 else 'low'
            }

        except Exception as e:
            logger.error(f"计算时间衰减失败: {e}")
            return {'error': str(e)}

    @staticmethod
    def _assess_liquidity_grade(open_interest: float, volume_24h: float) -> str:
        """评估流动性等级"""
        total_liquidity = open_interest + volume_24h

        if total_liquidity > 1_000_000:  # $1M+
            return "high"
        elif total_liquidity > 100_000:  # $100K+
            return "medium"
        elif total_liquidity > 10_000:   # $10K+
            return "low"
        else:
            return "very_low"

    @staticmethod
    def _assess_time_risk(hours_to_settlement: float) -> str:
        """评估时间风险"""
        if hours_to_settlement < 24:
            return "high"
        elif hours_to_settlement < 72:
            return "medium"
        elif hours_to_settlement < 168:  # 1 week
            return "low"
        else:
            return "very_low"

class VolatilityCalculator:
    """波动率计算工具 - 分析价格效率和异常波动"""

    @staticmethod
    def calculate_price_volatility(price_history: List[float], window_size: int = 24) -> Dict[str, Any]:
        """
        计算价格波动率

        Args:
            price_history: 历史价格数据
            window_size: 计算窗口大小

        Returns:
            波动率分析结果
        """
        try:
            if len(price_history) < 2:
                return {'error': '价格历史数据不足'}

            # 使用最近的数据
            recent_prices = price_history[-window_size:] if len(price_history) > window_size else price_history

            # 计算价格变化率
            price_changes = []
            for i in range(1, len(recent_prices)):
                if recent_prices[i-1] > 0:
                    change = (recent_prices[i] - recent_prices[i-1]) / recent_prices[i-1]
                    price_changes.append(change)

            if not price_changes:
                return {'error': '无法计算价格变化'}

            # 统计指标
            mean_change = statistics.mean(price_changes)
            std_change = statistics.stdev(price_changes) if len(price_changes) > 1 else 0

            # 年化波动率（假设数据是小时级别）
            annualization_factor = math.sqrt(24 * 365)  # 小时级别年化
            volatility = std_change * annualization_factor

            # 价格范围
            current_price = recent_prices[-1]
            price_range = max(recent_prices) - min(recent_prices)
            price_range_rate = price_range / max(current_price, 0.01)

            # 波动率等级
            volatility_level = VolatilityCalculator._assess_volatility_level(volatility)

            return {
                'volatility': volatility,
                'mean_change': mean_change,
                'std_change': std_change,
                'price_range': price_range,
                'price_range_rate': price_range_rate,
                'current_price': current_price,
                'min_price': min(recent_prices),
                'max_price': max(recent_prices),
                'volatility_level': volatility_level,
                'data_points': len(recent_prices),
                'window_size': window_size
            }

        except Exception as e:
            logger.error(f"计算价格波动率失败: {e}")
            return {'error': str(e)}

    @staticmethod
    def detect_price_anomalies(price_history: List[float], threshold: float = 2.0) -> Dict[str, Any]:
        """
        检测价格异常

        Args:
            price_history: 历史价格数据
            threshold: 异常检测阈值（标准差倍数）

        Returns:
            价格异常检测结果
        """
        try:
            if len(price_history) < 10:
                return {'error': '数据不足，无法检测异常'}

            recent_prices = price_history
            mean_price = statistics.mean(recent_prices)
            std_price = statistics.stdev(recent_prices)

            # 检测异常点
            anomalies = []
            for i, price in enumerate(recent_prices):
                z_score = abs((price - mean_price) / max(std_price, 0.001))
                if z_score > threshold:
                    anomalies.append({
                        'index': i,
                        'price': price,
                        'z_score': z_score,
                        'deviation_percent': abs((price - mean_price) / max(mean_price, 0.001)) * 100
                    })

            # 计算异常指标
            anomaly_rate = len(anomalies) / len(recent_prices)
            max_deviation = max([a['z_score'] for a in anomalies]) if anomalies else 0

            # 异常严重程度
            severity = VolatilityCalculator._assess_anomaly_severity(anomaly_rate, max_deviation)

            return {
                'anomalies': anomalies,
                'anomaly_count': len(anomalies),
                'anomaly_rate': anomaly_rate,
                'max_z_score': max_deviation,
                'severity_level': severity,
                'mean_price': mean_price,
                'std_price': std_price,
                'threshold_used': threshold,
                'is_significant': len(anomalies) > len(recent_prices) * 0.1  # 10%异常率阈值
            }

        except Exception as e:
            logger.error(f"检测价格异常失败: {e}")
            return {'error': str(e)}

    @staticmethod
    def calculate_efficiency_score(current_price: float, theoretical_price: float,
                                 volatility: float) -> Dict[str, Any]:
        """
        计算市场效率评分

        Args:
            current_price: 当前价格
            theoretical_price: 理论价格
            volatility: 价格波动率

        Returns:
            市场效率评分结果
        """
        try:
            # 价格效率偏差
            price_efficiency_deviation = abs(current_price - theoretical_price) / max(theoretical_price, 0.01)

            # 综合效率评分（0-100，100表示完全有效）
            # 价格偏差权重50%，波动率权重50%
            price_efficiency_score = max(0, 100 - price_efficiency_deviation * 100) * 0.5

            # 波动率对效率的影响（过高波动率降低效率评分）
            volatility_adjustment = max(0, 100 - min(volatility * 100, 100)) * 0.5

            total_efficiency_score = price_efficiency_score + volatility_adjustment

            # 效率等级
            efficiency_grade = VolatilityCalculator._assess_efficiency_grade(total_efficiency_score)

            return {
                'current_price': current_price,
                'theoretical_price': theoretical_price,
                'price_deviation': price_efficiency_deviation,
                'volatility': volatility,
                'price_efficiency_score': price_efficiency_score,
                'volatility_adjustment': volatility_adjustment,
                'total_efficiency_score': total_efficiency_score,
                'efficiency_grade': efficiency_grade,
                'is_inefficient': total_efficiency_score < 70,  # 70分以下认为低效
                'correction_potential': max(0, price_efficiency_deviation * theoretical_price)
            }

        except Exception as e:
            logger.error(f"计算效率评分失败: {e}")
            return {'error': str(e)}

    @staticmethod
    def _assess_volatility_level(volatility: float) -> str:
        """评估波动率等级"""
        if volatility > 2.0:
            return "very_high"
        elif volatility > 1.0:
            return "high"
        elif volatility > 0.5:
            return "medium"
        elif volatility > 0.2:
            return "low"
        else:
            return "very_low"

    @staticmethod
    def _assess_anomaly_severity(anomaly_rate: float, max_z_score: float) -> str:
        """评估异常严重程度"""
        if anomaly_rate > 0.2 or max_z_score > 4:
            return "severe"
        elif anomaly_rate > 0.1 or max_z_score > 3:
            return "moderate"
        elif anomaly_rate > 0.05 or max_z_score > 2:
            return "mild"
        else:
            return "normal"

    @staticmethod
    def _assess_efficiency_grade(score: float) -> str:
        """评估效率等级"""
        if score >= 90:
            return "excellent"
        elif score >= 80:
            return "good"
        elif score >= 70:
            return "fair"
        elif score >= 60:
            return "poor"
        else:
            return "very_poor"

# 使用示例和测试
if __name__ == "__main__":
    """测试计算工具"""

    print("🧪 测试机会检测计算工具")
    print("=" * 50)

    # 测试1: Yes/No套利计算
    print("\n1️⃣ 测试Yes/No套利计算:")
    yes_price = 0.45
    no_price = 0.52
    arbitrage_result = PriceCalculator.calculate_yes_no_arbitrage(yes_price, no_price)
    print(f"   Yes价格: {yes_price}, No价格: {no_price}")
    print(f"   套利收益: {arbitrage_result['arbitrage_profit']:.4f}")
    print(f"   是否有机会: {arbitrage_result['is_opportunity']}")
    print(f"   风险等级: {arbitrage_result['risk_level']}")

    # 测试2: 市场深度计算
    print("\n2️⃣ 测试市场深度计算:")
    mock_orderbook = OrderBook(
        token_id="test_token",
        bids=[OrderBookLevel(0.48, 100), OrderBookLevel(0.47, 200)],
        asks=[OrderBookLevel(0.52, 150), OrderBookLevel(0.53, 100)]
    )
    depth_result = LiquidityCalculator.calculate_market_depth(mock_orderbook)
    print(f"   买盘深度: {depth_result['bid_depth']}")
    print(f"   卖盘深度: {depth_result['ask_depth']}")
    print(f"   总深度: {depth_result['total_depth']}")
    print(f"   不平衡度: {depth_result['imbalance_ratio']:.3f}")

    # 测试3: 价格波动率计算
    print("\n3️⃣ 测试价格波动率计算:")
    mock_prices = [0.5, 0.52, 0.48, 0.55, 0.49, 0.51, 0.53, 0.47, 0.54, 0.50]
    volatility_result = VolatilityCalculator.calculate_price_volatility(mock_prices)
    print(f"   波动率: {volatility_result.get('volatility', 0):.4f}")
    print(f"   价格范围: {volatility_result.get('price_range_rate', 0):.4f}")
    print(f"   波动等级: {volatility_result.get('volatility_level', 'unknown')}")

    # 测试4: 异常检测
    print("\n4️⃣ 测试价格异常检测:")
    anomaly_result = VolatilityCalculator.detect_price_anomalies(mock_prices)
    print(f"   异常数量: {anomaly_result.get('anomaly_count', 0)}")
    print(f"   异常率: {anomaly_result.get('anomaly_rate', 0):.3f}")
    print(f"   严重程度: {anomaly_result.get('severity_level', 'unknown')}")

    print("\n✅ 计算工具测试完成")