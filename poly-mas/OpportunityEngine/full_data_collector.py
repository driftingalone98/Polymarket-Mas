#!/usr/bin/env python3
"""
Polymarket全量数据收集器V3 - 基于Gamma API + CLOB API的混合架构
实现 Event → Market → Token 的清晰数据层级结构，支持增量更新
"""

import os
import sys
import time
import json
import sqlite3
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple
import requests

# 导入缓存管理器（本地版本）
from cache_manager import CacheManager, cache_simple, get_simple, cache_simple_batch

# 设置详细日志 - 使用项目目录下的 logs 文件夹
from pathlib import Path
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent  # 项目根目录
logs_dir = project_root / 'logs'
logs_dir.mkdir(exist_ok=True)  # 确保 logs 目录存在
log_file = logs_dir / 'polymarket_full_collection.log'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(str(log_file)),  # FileHandler 需要字符串路径
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 添加项目路径
src_dir = project_root / 'src'
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

class SmartRateLimiter:
    """智能API限流器 - 基于官方Rate Limits优化"""

    def __init__(self):
        # 官方API限制 (请求数 / 时间窗口秒)
        self.rate_limits = {
            'clob_book': {'limit': 1500, 'window': 10},         # 150/s
            'clob_market': {'limit': 50, 'window': 10},         # 5/s ⚠️ 最严格
            'clob_prices_history': {'limit': 1000, 'window': 10}, # 100/s
            'gamma_events': {'limit': 300, 'window': 10},        # 30/s
            'data_api': {'limit': 1000, 'window': 10},           # 100/s
        }

        # 建议调用间隔（留余量，80%利用率）
        self.intervals = {
            'clob_book': 0.01,           # 10ms = 100/s (预留安全边际)
            'clob_market': 0.25,         # 250ms = 4/s (最严格的API)
            'clob_prices_history': 0.02, # 20ms = 50/s (预留安全边际)
            'gamma_events': 0.05,        # 50ms = 20/s (预留安全边际)
            'data_api': 0.02,            # 20ms = 50/s (预留安全边际)
        }

        # 请求计数器
        self.counters = {api: {'count': 0, 'window_start': time.time()} for api in self.rate_limits}

    def make_request(self, api_type: str = 'default'):
        """智能限流请求"""
        current_time = time.time()

        if api_type not in self.intervals:
            # 默认延迟：100ms = 10/s
            time.sleep(0.1)
            return

        interval = self.intervals[api_type]
        rate_limit = self.rate_limits[api_type]

        # 检查时间窗口
        counter = self.counters[api_type]
        if current_time - counter['window_start'] >= rate_limit['window']:
            # 重置窗口
            counter['count'] = 0
            counter['window_start'] = current_time

        # 检查是否超过限制
        if counter['count'] >= rate_limit['limit']:
            # 等待到下一个窗口
            wait_time = rate_limit['window'] - (current_time - counter['window_start'])
            if wait_time > 0:
                logger.warning(f"🚨 API {api_type} 达到限流，等待 {wait_time:.1f}s")
                time.sleep(wait_time)
                counter['count'] = 0
                counter['window_start'] = time.time()

        # 执行请求
        counter['count'] += 1
        time.sleep(interval)

        # 警告检查
        if counter['count'] > rate_limit['limit'] * 0.8:
            logger.warning(f"⚠️ API {api_type} 使用率过高: {counter['count']}/{rate_limit['limit']}")

    def get_stats(self) -> Dict:
        """获取限流统计"""
        stats = {}
        current_time = time.time()

        for api_type, counter in self.counters.items():
            window_elapsed = current_time - counter['window_start']
            rate_limit = self.rate_limits[api_type]

            stats[api_type] = {
                'current_count': counter['count'],
                'limit': rate_limit['limit'],
                'window_elapsed': f"{window_elapsed:.1f}s",
                'utilization': f"{counter['count']/rate_limit['limit']*100:.1f}%"
            }

        return stats


class PolymarketDataCollectorV3:
    """
    Polymarket数据收集器V3

    架构:
    1. Gamma API → 市场发现、基础信息获取
    2. CLOB API → 价格历史、交易数据
    3. Event → Market → Token 清晰层级
    4. 支持增量更新
    5. 智能API限流控制
    """

    def __init__(self, test_mode=True, test_events=3):
        """初始化PostgreSQL数据收集器

        Args:
            test_mode: 是否启用测试模式（限制数据量）
            test_events: 测试模式下处理的事件数量
        """
        logger.info("🚀 初始化Polymarket全量数据收集器")

        self.gamma_api_base = "https://gamma-api.polymarket.com"
        self.clob_api_base = "https://clob.polymarket.com"

        # 测试模式配置
        self.test_mode = test_mode
        if test_mode:
            self.max_events = test_events  # 测试模式限制事件数量
            logger.info(f"🧪 测试模式启用，限制处理 {test_events} 个事件")
        else:
            self.max_events = None  # 正式模式：无限制，获取所有事件

        self.stats = {
            'start_time': datetime.now(timezone.utc),
            'events_count': 0,
            'markets_count': 0,
            'active_markets_count': 0,  # 活跃市场数量
            'tokens_count': 0,
            'price_records': 0,
            'cache_hits': 0,  # 缓存命中次数
            'cache_misses': 0,  # 缓存未命中次数
            'errors': []
        }

        logger.info(f"📊 配置参数:")
        logger.info(f"   Gamma API: {self.gamma_api_base}")
        logger.info(f"   CLOB API: {self.clob_api_base}")
        logger.info(f"   最大事件数: {self.max_events}")

        # 初始化智能限流器
        self.rate_limiter = SmartRateLimiter()
        logger.info("✅ 智能API限流器已初始化 (基于官方Rate Limits)")
        logger.info("   📊 /markets/{id}: 4/s (最严格)")
        logger.info("   📊 /book: 100/s")
        logger.info("   📊 /prices-history: 50/s")
        logger.info("   📊 /events: 20/s")

        # 初始化缓存管理器
        try:
            self.cache = CacheManager()
            logger.info("✅ 缓存管理器已初始化")
        except Exception as e:
            logger.warning(f"⚠️ 缓存管理器初始化失败，将不使用缓存: {e}")
            self.cache = None

        # 初始化PostgreSQL数据库连接
        try:
            from tools.polymarket_db import PolymarketPostgreSQLDB
            self.db = PolymarketPostgreSQLDB()
            logger.info("✅ PostgreSQL数据库连接已初始化")
        except Exception as e:
            logger.error(f"❌ PostgreSQL数据库连接失败: {e}")
            self.db = None

    def init_database(self) -> bool:
        """初始化数据库连接"""
        logger.info("🔍 初始化数据库连接...")

        if not self.db:
            logger.error("❌ 数据库未初始化")
            return False

        try:
            # 测试数据库连接
            if self.db.test_connection():
                logger.info("✅ PostgreSQL数据库连接正常")
                return True
            else:
                logger.error("❌ PostgreSQL数据库连接测试失败")
                return False
        except Exception as e:
            logger.error(f"❌ 数据库初始化失败: {e}")
            return False

    def simple_request(self, url: str, params: Dict = None, api_type: str = 'default') -> Optional[Dict]:
        """智能请求 + 基于官方限流控制 + 重试"""
        # 检测API类型
        if 'gamma-api' in url:
            if '/events' in url:
                api_type = 'gamma_events'
            else:
                api_type = 'gamma_events'  # 其他gamma接口
        elif 'clob.polymarket.com' in url:
            if '/book' in url:
                api_type = 'clob_book'
            elif '/markets/' in url:
                api_type = 'clob_market'
            elif '/prices-history' in url:
                api_type = 'clob_prices_history'
            elif '/data' in url:
                api_type = 'data_api'

        self.rate_limiter.make_request(api_type)

        for attempt in range(2):  # 最多重试1次
            try:
                response = requests.get(url, params=params, timeout=10)

                if response.status_code == 429:  # 限流
                    if attempt == 0:
                        logger.warning(f"⚠️ API {api_type} 触发限流，等待10秒重试")
                        time.sleep(10)
                        continue
                    else:
                        logger.error(f"❌ API {api_type} 限流重试失败")
                        return None

                response.raise_for_status()
                return response

            except Exception as e:
                if attempt == 0:
                    logger.warning(f"⚠️ API {api_type} 请求失败，快速重试: {e}")
                    time.sleep(1)
                else:
                    logger.error(f"❌ API {api_type} 请求最终失败: {e}")
                    return None

        return None

    def get_active_events_from_gamma(self, limit: int = None) -> List[Dict]:
        """从Gamma API获取活跃事件（支持分页）"""
        try:
            if self.test_mode:
                # 测试模式：限制事件数量
                event_limit = limit or self.max_events
                logger.info(f"🔍 从Gamma API获取活跃事件 (限制: {event_limit}个)...")
                params = {
                    'closed': False,
                    'limit': event_limit,
                    'offset': 0,
                    'order': 'id',
                    'ascending': False
                }

                url = f"{self.gamma_api_base}/events"
                logger.info(f"📡 请求: {url}")
                logger.info(f"📝 参数: {params}")

                self.rate_limiter.make_request('gamma_events')  # 使用Gamma API限流
                response = requests.get(url, params=params, timeout=15)

                if response.status_code == 200:
                    events = response.json()
                    if isinstance(events, list):
                        logger.info(f"✅ 测试模式获取到 {len(events)} 个活跃事件")
                        return events[:event_limit]  # 确保不超过限制
                    else:
                        logger.error(f"❌ 响应格式错误: {type(events)}")
                        return []
                else:
                    logger.error(f"❌ Gamma API请求失败: HTTP {response.status_code} - {response.text}")
                    return []

            else:
                # 正式模式：分页获取所有事件
                logger.info(f"🔍 从Gamma API分页获取所有活跃事件...")

                all_events = []
                offset = 0
                page_size = 100

                while True:
                    params = {
                        'closed': False,
                        'limit': page_size,
                        'offset': offset,
                        'order': 'id',
                        'ascending': False
                    }

                    url = f"{self.gamma_api_base}/events"
                    logger.info(f"📡 获取第 {offset//page_size + 1} 页 (offset={offset}, limit={page_size})")

                    response = self.simple_request(url, params)

                    if response and response.status_code == 200:
                        events = response.json()

                        if not events:  # 没有更多数据
                            logger.info("✅ 已获取所有可用数据")
                            break

                        all_events.extend(events)
                        logger.info(f"✅ 第 {offset//page_size + 1} 页获取到 {len(events)} 个事件，总计: {len(all_events)}")

                        offset += page_size  # 关键：增加offset获取下一页
                    else:
                        logger.error(f"❌ Gamma API请求失败: HTTP {response.status_code} - {response.text}")
                        break

                logger.info(f"🎉 总共获取到 {len(all_events)} 个活跃事件")

                # 显示前几个事件详情
                for i, event in enumerate(all_events[:5]):  # 只显示前5个
                    logger.info(f"   📋 事件 {i+1}: {event.get('title', 'Unknown')[:50]}...")
                    logger.info(f"      🆔 ID: {event.get('id', 'N/A')}")
                    logger.info(f"      📈 市场数: {len(event.get('markets', []))}")

                if len(all_events) > 5:
                    logger.info(f"   ... 还有 {len(all_events) - 5} 个事件")

                return all_events

        except Exception as e:
            logger.error(f"❌ 获取活跃事件失败: {e}")
            self.stats['errors'].append(f"Gamma API: {str(e)}")
            return []

    def fetch_orderbook(self, token_id: str) -> Dict:
        """获取订单簿数据（带缓存优化 + 智能限流）"""
        cache_key = f"orderbook:{token_id}"

        # 1. 先检查缓存（订单簿数据变化较快，缓存2分钟）
        if self.cache:
            cached_data = get_simple(cache_key)
            if cached_data:
                self.stats['cache_hits'] += 1
                logger.debug(f"📊 订单簿缓存命中: {token_id[:16]}...")
                return cached_data
            else:
                self.stats['cache_misses'] += 1

        # 2. 缓存未命中，调用API（使用clob_book限流：100/s）
        max_retries = 2
        for attempt in range(max_retries):
            try:
                self.rate_limiter.make_request('clob_book')  # 使用订单簿专用限流

                url = f"{self.clob_api_base}/book"
                params = {'token_id': token_id}

                response = requests.get(url, params=params, timeout=15)
                response.raise_for_status()

                orderbook_data = response.json()

                # 3. 缓存结果（2分钟过期）
                if self.cache and orderbook_data:
                    cache_simple(cache_key, orderbook_data, ttl=120)
                    logger.debug(f"📊 订单簿已缓存: {token_id[:16]}...")

                return orderbook_data

            except Exception as e:
                if attempt == max_retries - 1:
                    logger.warning(f"   ⚠️ 订单簿获取失败 {token_id[:16]}: {e}")
                    return {}
                else:
                    time.sleep(0.5)

    def batch_fetch_price_history(self, token_ids: List[str]) -> Dict[str, List[Dict]]:
        """批量获取价格历史，优化API调用"""
        results = {}

        # 1. 批量检查缓存
        cache_keys = {f"price_history:{token_id}": token_id for token_id in token_ids}
        uncached_tokens = []

        if self.cache:
            # 尝试批量获取缓存数据
            for cache_key, token_id in cache_keys.items():
                cached_data = get_simple(cache_key)
                if cached_data:
                    results[token_id] = cached_data
                    self.stats['cache_hits'] += 1
                else:
                    uncached_tokens.append(token_id)
                    self.stats['cache_misses'] += 1
        else:
            uncached_tokens = token_ids

        # 2. 对未缓存的token调用API
        for token_id in uncached_tokens:
            try:
                logger.info(f"💰 获取token价格历史: {token_id[:16]}...")
                price_data = self.fetch_price_history_simple(token_id)
                if price_data:
                    results[token_id] = price_data
                    time.sleep(0.1)  # 短暂延迟避免限流
            except Exception as e:
                logger.warning(f"❌ 批量价格获取失败 {token_id[:16]}: {e}")

        logger.info(f"💰 批量获取完成: {len(results)}/{len(token_ids)} 个成功")
        return results

    def cache_market_status(self, market: Dict):
        """缓存市场状态信息"""
        if not self.cache:
            return

        market_id = market.get('id')
        if not market_id:
            return

        cache_key = f"market_status:{market_id}"
        status_data = {
            'active': market.get('active', False),
            'closed': market.get('closed', False),
            'accepting_orders': market.get('accepting_orders', False),
            'archived': market.get('archived', False),
            'last_updated': datetime.now(timezone.utc).isoformat()
        }

        # 市场状态缓存5分钟
        cache_simple(cache_key, status_data, ttl=300)

    def get_cached_market_status(self, market_id: str) -> Optional[Dict]:
        """获取缓存的市场状态"""
        if not self.cache:
            return None

        cache_key = f"market_status:{market_id}"
        return get_simple(cache_key)

    def is_safe_for_arbitrage(self, market: Dict) -> Tuple[bool, str]:
        """检查市场是否安全适合套利（基于官方文档指导）"""
        try:
            # 1. 核心交易状态检查 - accepting_orders 是最可靠的指标
            if not market.get('accepting_orders', False):
                return False, "市场不接受订单"

            # 2. 基础状态检查
            if market.get('closed', False):
                return False, "市场已关闭"

            if market.get('archived', False):
                return False, "市场已归档"

            # 3. 排除已确定结果的市场
            tokens = market.get('tokens', [])
            if any(t.get('winner', False) for t in tokens):
                return False, "已有确定的获胜token"

            # 4. 订单延迟检查（体育市场等特殊情况）
            if market.get('seconds_delay', 0) > 0:
                return False, f"订单延迟 {market.get('seconds_delay')}s"

            # 5. 检查是否为真正活跃的市场
            # 一些市场可能显示active=true但实际上已无交易活动
            if not market.get('active', False):
                return False, "市场不活跃"

            return True, "安全检查通过"

        except Exception as e:
            logger.warning(f"安全检查异常: {e}")
            return False, f"安全检查异常: {str(e)}"

    def filter_tradeable_markets(self, markets: List[Dict]) -> List[Dict]:
        """过滤出可安全交易的市场"""
        safe_markets = []
        unsafe_count = 0

        for market in markets:
            is_safe, reason = self.is_safe_for_arbitrage(market)

            if is_safe:
                market['_safety_check'] = 'PASS'
                market['_safety_reason'] = reason
                safe_markets.append(market)
            else:
                market['_safety_check'] = 'FAIL'
                market['_safety_reason'] = reason
                unsafe_count += 1
                logger.debug(f"   ❌ 市场不安全: {market.get('question', '')[:50]}... - {reason}")

        logger.info(f"🛡️ 安全检查完成: {len(safe_markets)}/{len(markets)} 市场通过检查")

        if unsafe_count > 0:
            logger.info(f"   ❌ 不安全市场: {unsafe_count} 个（已过滤）")

        return safe_markets

    def fetch_market_trades_events(self, limit: int = 100) -> List[Dict]:
        """步骤3：获取公开市场交易数据（无需认证的Data API）"""
        try:
            # 尝试导入数据客户端
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(current_dir)), 'src'))
            from data.client import PolymarketClient as DataClient

            # 初始化数据客户端（无需认证）
            data_client = DataClient()
            print(f"   📊 获取公开市场交易数据...")

            # 使用Data API的get_trades方法获取公开交易数据
            # 这是完全公开的API，无需任何认证
            market_trades = data_client.get_trades(limit=limit)

            print(f"   ✅ 获取到 {len(market_trades)} 条公开市场交易")

            # 转换为统一格式
            formatted_trades = []
            for trade in market_trades:
                if isinstance(trade, dict):
                    formatted_trades.append({
                        'id': trade.get('id'),
                        'assetId': trade.get('asset_id') or trade.get('assetId'),
                        'price': float(trade.get('price', 0)),
                        'size': float(trade.get('size', 0)),
                        'side': trade.get('side'),  # BUY/SELL
                        'timestamp': trade.get('timestamp'),  # 交易时间
                        'transactionHash': trade.get('transaction_hash'),
                        'maker': trade.get('maker', trade.get('maker_address', '')),
                        'taker': trade.get('taker', trade.get('taker_address', '')),
                        'market': trade.get('market'),  # 市场标识
                        'source': 'public_market_trades'  # 标记数据来源
                    })

            print(f"   ✅ 成功处理 {len(formatted_trades)} 条公开市场交易")
            return formatted_trades

        except ImportError as e:
            print(f"   ⚠️ 数据客户端导入失败: {e}")
            return []
        except Exception as e:
            print(f"   ❌ 公开市场交易数据获取失败: {e}")
            import traceback
            traceback.print_exc()
            return []

    def fetch_trades(self, token_id: str, limit: int = 100) -> List[Dict]:
        """步骤3：按token获取个人交易记录（需要L2认证）- 仅用于查询自己的交易"""
        try:
            # 尝试导入CLOB客户端
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(current_dir)), 'src'))
            from client.polymarket_client import PolymarketClobClient
            from py_clob_client.clob_types import TradeParams

            # 初始化CLOB客户端（自动处理L2认证）
            clob_client = PolymarketClobClient()
            print(f"   📊 获取个人交易记录: token_id={token_id[:16]}...")

            # 使用CLOB客户端的底层get_trades方法，传递TradeParams
            # 这会自动使用正确的L2认证和HMAC签名
            trade_params = TradeParams(asset_id=token_id)
            trades_data = clob_client.client.get_trades(params=trade_params)

            # 处理返回的数据结构
            if isinstance(trades_data, dict) and 'data' in trades_data:
                trades = trades_data['data']
            elif isinstance(trades_data, list):
                trades = trades_data
            else:
                trades = []

            # 限制返回数量
            trades = trades[:limit] if len(trades) > limit else trades

            print(f"   ✅ CLOB客户端返回 {len(trades)} 条个人交易记录")

            # 转换为统一格式
            formatted_trades = []
            for trade in trades:
                if isinstance(trade, dict):
                    formatted_trades.append({
                        'id': trade.get('id'),
                        'market': trade.get('market'),
                        'assetId': trade.get('asset_id') or trade.get('assetId') or token_id,
                        'price': float(trade.get('price', 0)),
                        'size': float(trade.get('size', 0)),
                        'side': trade.get('side'),
                        'maker': trade.get('maker', trade.get('maker_address', '')),
                        'matchTime': trade.get('match_time') or trade.get('timestamp'),
                        'status': trade.get('status', 'filled'),
                        'transactionHash': trade.get('transaction_hash') or trade.get('transactionHash'),
                        'source': 'personal_trades'  # 标记为个人交易记录
                    })

            print(f"   ✅ 成功处理 {len(formatted_trades)} 条个人交易")
            return formatted_trades

        except ImportError as e:
            print(f"   ⚠️ CLOB客户端导入失败 token_id={token_id}: {e}")
            print(f"   提示: 安装py_clob_client: pip install py_clob_client")
            return []
        except Exception as e:
            print(f"   ❌ 个人交易记录获取失败 token_id={token_id}: {e}")
            import traceback
            traceback.print_exc()
            return []

    def fetch_price_history_simple(self, token_id: str) -> List[Dict]:
        """从CLOB API获取价格历史（带缓存优化）"""
        cache_key = f"price_history:{token_id}"

        # 1. 先检查缓存
        if self.cache:
            cached_data = get_simple(cache_key)
            if cached_data:
                self.stats['cache_hits'] += 1
                logger.debug(f"💰 价格历史缓存命中: {token_id[:16]}...")
                return cached_data
            else:
                self.stats['cache_misses'] += 1

        # 2. 缓存未命中，调用API
        try:
            url = f"{self.clob_api_base}/prices-history"
            params = {
                'market': token_id,
                'interval': 'max'
            }

            response = self.simple_request(url, params, 'clob_prices_history')

            if response and response.status_code == 200:
                data = response.json()
                if isinstance(data, dict) and 'history' in data:
                    price_history = data['history']
                    if price_history and isinstance(price_history, list):
                        formatted_prices = []
                        for price_point in price_history:
                            if isinstance(price_point, dict):
                                timestamp = price_point.get('t')
                                price = price_point.get('p')
                                if timestamp is not None and price is not None:
                                    formatted_prices.append({
                                        'token_id': token_id,
                                        'timestamp': timestamp,
                                        'price': float(price)
                                    })

                        # 3. 缓存结果（15分钟过期）
                        if self.cache and formatted_prices:
                            cache_simple(cache_key, formatted_prices, ttl=900)
                            logger.debug(f"💰 价格历史已缓存: {token_id[:16]}..., {len(formatted_prices)} 条记录")

                        return formatted_prices
            return []

        except Exception as e:
            logger.warning(f"   ❌ 价格获取失败 {token_id[:16]}: {e}")
            return []

    def save_event(self, event: Dict) -> str:
        """保存事件数据（使用PostgreSQL）"""
        if not self.db:
            print("   ❌ 数据库未初始化")
            return ''

        return self.db.save_event(event)

    def save_market_and_tokens(self, market: Dict, event_id: str) -> bool:
        """保存市场和代币（使用PostgreSQL）"""
        if not self.db:
            print("   ❌ 数据库未初始化")
            return False

        success = self.db.save_market_and_tokens(market, event_id)
        if success:
            self.stats['markets_count'] += 1
            # 判断市场状态
            is_active = (market.get('active', False) and
                        market.get('closed', False) == False and
                        market.get('archived', False) == False)
            if is_active:
                self.stats['active_markets_count'] += 1

            # 计算代币数量
            clob_token_ids = market.get('clobTokenIds', [])
            if isinstance(clob_token_ids, str):
                try:
                    import json
                    clob_token_ids = json.loads(clob_token_ids)
                except:
                    clob_token_ids = [clob_token_ids] if clob_token_ids else []

            self.stats['tokens_count'] += len(clob_token_ids)

        return success

    def save_price_history(self, price_data: List[Dict]) -> bool:
        """保存价格历史（使用PostgreSQL）"""
        if not self.db:
            print("   ❌ 数据库未初始化")
            return False

        if not price_data:
            return True

        # 禁用price_history存储以节省空间，改为实时API调用
        # new_count = self.db.save_price_history(price_data)
        # self.stats['price_records'] += new_count

        # 只记录数量但不保存到数据库
        if price_data:
            self.stats['price_records'] += len(price_data)

        return True

    def save_market(self, market: Dict, event_id: str) -> bool:
        """保存单个Market - Gamma Structure（支持condition_id为空）"""
        try:
            market_id = market.get('id')
            condition_id = market.get('conditionId')

            # 从clobTokenIds和outcomes构建Tokens数据
            tokens = []
            saved_tokens = 0

            # 解析clobTokenIds和outcomes来构建tokens
            clob_token_ids_str = market.get('clobTokenIds', '[]')
            outcomes_str = market.get('outcomes', '[]')

            try:
                import json
                clob_token_ids = json.loads(clob_token_ids_str)
                outcomes = json.loads(outcomes_str)

                # 构建tokens数据
                for i, token_id in enumerate(clob_token_ids):
                    if i < len(outcomes):
                        tokens.append({
                            'tokenId': token_id,
                            'outcome': outcomes[i],
                            'winner': False  # 默认值，后续可以更新
                        })

            except (json.JSONDecodeError, Exception) as e:
                print(f"   ⚠️ Market {market_id[:10]}... Token解析失败: {e}")
                tokens = []

            # 检查market是否完整（可获取详细数据）
            if not condition_id:
                print(f"   ⚠️ Market {market_id[:10]}... 缺少condition_id，无法获取trades，跳过详细数据")
                all_trades = []
                all_price_history = []
                orderbooks = {}
            elif not tokens:
                print(f"   ⚠️ Market {market_id[:10]}... 缺少有效tokens，无法获取orderbook，跳过详细数据")
                all_trades = []
                all_price_history = []
                orderbooks = {}
            else:
                print(f"   📈 获取market {market_id[:10]}... 的详细数据，tokens: {len(tokens)}个")

                # 获取每个token的数据（公开API，无需认证）
                trades_by_token = {}
                price_history_by_token = {}
                orderbooks = {}

                for token in tokens:
                    token_id = token.get('tokenId')
                    if token_id:
                        trades_by_token[token_id] = self.fetch_trades(token_id)
                        price_history_by_token[token_id] = self.fetch_price_history(token_id)
                        orderbooks[token_id] = self.fetch_orderbook(token_id)

                # 合并所有trades和price history
                all_trades = []
                all_price_history = []

                for token_id, trades in trades_by_token.items():
                    all_trades.extend(trades)

                for token_id, price_history in price_history_by_token.items():
                    all_price_history.extend(price_history)

            # 现在统一使用一个数据库连接进行所有写入操作
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            cursor = conn.cursor()

            # 设置连接超时
            conn.execute("PRAGMA busy_timeout=30000")

            # 保存Market基础信息（使用market.id作为主键）
            cursor.execute("""
                INSERT OR REPLACE INTO markets
                (id, condition_id, event_id, question, question_id, market_slug,
                 neg_risk, closed, active, enable_order_book, min_tick_size, min_order_size)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                market_id,
                condition_id,  # 可以为空
                event_id,
                market.get('question'),
                market.get('questionId'),
                market.get('slug'),
                market.get('negRisk', False),
                market.get('closed', False),
                market.get('active', True),
                market.get('enableOrderBook', True),
                market.get('minTickSize', 0.01),
                market.get('minOrderSize', 10.0)
            ))

            # 只有当market完整时才保存Tokens和相关数据
            if condition_id and tokens:
                # 保存Tokens及其订单簿数据
                for token in tokens:
                    token_id = token.get('tokenId')
                    if token_id:
                        cursor.execute("""
                            INSERT OR REPLACE INTO tokens
                            (token_id, condition_id, outcome, winner)
                            VALUES (?, ?, ?, ?)
                        """, (
                            token_id,
                            condition_id,
                            token.get('outcome'),
                            token.get('winner', False)
                        ))
                        saved_tokens += 1

                        # 保存订单簿数据
                        orderbook = orderbooks.get(token_id)
                        if orderbook:
                            for side in ['bids', 'asks']:
                                levels = orderbook.get(side, [])
                                for level in levels:
                                    cursor.execute("""
                                        INSERT OR REPLACE INTO orderbook
                                        (token_id, side, price, size, timestamp, hash)
                                        VALUES (?, ?, ?, ?, ?, ?)
                                    """, (
                                        token_id,
                                        side.replace('s', ''),  # bids -> bid, asks -> ask
                                        level.get('price'),
                                        level.get('size'),
                                        orderbook.get('timestamp'),
                                        level.get('hash')
                                    ))

                # 保存交易数据
                for trade in all_trades:
                    cursor.execute("""
                        INSERT OR REPLACE INTO trades
                        (id, market, asset_id, maker_address, price, size, side, match_time, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        trade.get('id'),
                        condition_id,
                        trade.get('assetId'),
                        trade.get('maker'),
                        trade.get('price'),
                        trade.get('size'),
                        trade.get('side'),
                        trade.get('matchTime'),
                        trade.get('status', 'filled')
                    ))

                # 保存价格历史数据
                for price_data in all_price_history:
                    for token in tokens:
                        token_id = token.get('tokenId')
                        if token_id and price_data:
                            cursor.execute("""
                                INSERT OR REPLACE INTO price_history
                                (token_id, price, timestamp)
                                VALUES (?, ?, ?)
                            """, (
                                token_id,
                                price_data.get('price'),
                                price_data.get('timestamp')
                            ))

            conn.commit()
            conn.close()

            # 更新统计
            self.stats['markets_count'] += 1

            # 只有完整的market才返回tokens数量
            if condition_id and tokens:
                self.stats['tokens_count'] += saved_tokens
            else:
                self.stats['markets_incomplete'] += 1

            return True

        except Exception as e:
            print(f"❌ Market保存失败 {market.get('id')}: {e}")
            return False

    def collect_market_trades(self):
        """收集公开市场交易数据（回测核心数据）"""
        try:
            print("   📊 获取公开市场交易数据（无需认证）...")

            # 使用fetch_market_trades_events获取公开交易数据
            trades = self.fetch_market_trades_events(limit=1000)  # 获取更多数据用于回测

            if trades:
                print(f"   ✅ 获取到 {len(trades)} 条公开市场交易数据")

                # 保存到数据库
                conn = sqlite3.connect(self.db_path, timeout=30.0)
                cursor = conn.cursor()

                trades_saved = 0
                for trade in trades:
                    try:
                        cursor.execute("""
                            INSERT OR REPLACE INTO trades
                            (id, market, asset_id, maker_address, price, size, side, match_time, status)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            trade.get('id', f"trade_{hash(str(trade))}"),
                            trade.get('market', 'unknown'),
                            trade.get('assetId'),
                            trade.get('maker', ''),
                            trade.get('price'),
                            trade.get('size'),
                            trade.get('side'),
                            trade.get('timestamp'),
                            'filled'
                        ))
                        trades_saved += 1

                    except Exception as e:
                        print(f"   ⚠️ Trade保存失败: {e}")
                        continue

                conn.commit()
                conn.close()

                print(f"   ✅ 成功保存 {trades_saved} 条市场交易数据到数据库")
                self.stats['trades_count'] = trades_saved

                # 分析交易数据
                buy_trades = [t for t in trades if t.get('side') == 'BUY']
                sell_trades = [t for t in trades if t.get('side') == 'SELL']

                if trades:
                    avg_price = sum(t.get('price', 0) for t in trades) / len(trades)
                    total_volume = sum(t.get('size', 0) for t in trades)

                    print(f"   📊 交易数据分析:")
                    print(f"      买单数量: {len(buy_trades)}")
                    print(f"      卖单数量: {len(sell_trades)}")
                    print(f"      平均价格: {avg_price:.4f}")
                    print(f"      总交易量: {total_volume:.2f}")

            else:
                print("   ⚠️ 没有获取到公开市场交易数据")
                self.stats['trades_count'] = 0

        except Exception as e:
            print(f"   ❌ 公开市场交易数据收集失败: {e}")
            import traceback
            traceback.print_exc()
            self.stats['trades_count'] = 0


    def save_collection_stats(self):
        """保存收集统计"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            collection_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
            total_time = (datetime.now(timezone.utc) - self.stats['start_time']).total_seconds()

            cursor.execute("""
                INSERT INTO collection_stats
                (collection_type, records_processed, records_inserted, collection_time_ms, collection_date)
                VALUES (?, ?, ?, ?, ?)
            """, (
                'full_import_official_api',
                self.stats['events_count'],
                self.stats['markets_count'] + self.stats['tokens_count'],
                int(total_time * 1000),
                collection_date
            ))

            cursor.execute("""
                INSERT INTO collection_stats
                (collection_type, records_processed, records_inserted, collection_time_ms, collection_date)
                VALUES (?, ?, ?, ?, ?)
            """, (
                'full_import_official_api',
                self.stats['events_count'],
                self.stats['markets_count'],
                int(total_time * 1000),
                collection_date
            ))

            # 保存市场交易数据统计
            if hasattr(self.stats, 'trades_count'):
                cursor.execute("""
                    INSERT INTO collection_stats
                    (collection_type, records_processed, records_inserted, collection_time_ms, collection_date)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    'public_market_trades',
                    self.stats['trades_count'],
                    self.stats['trades_count'],
                    int(total_time * 1000),
                    collection_date
                ))

            conn.commit()
            conn.close()

        except Exception as e:
            print(f"❌ 统计保存失败: {e}")

    def collect_full_data(self, max_events: int = None) -> bool:
        """完整的数据收集流程（V3架构）"""
        print("🚀 开始V3数据收集...")
        print("=" * 60)

        # 1. 初始化
        if not self.init_database():
            return False

        # 2. 获取事件
        events = self.get_active_events_from_gamma(max_events or self.max_events)
        if not events:
            print("❌ 无事件数据")
            return False

        # 3. 处理每个事件
        for event in events:
            try:
                event_id = str(event.get('id', ''))
                event_title = event.get('title', 'Unknown Event')

                print(f"\n📋 处理事件: {event_title}")
                print(f"   ID: {event_id}")

                # 保存事件
                saved_event_id = self.save_event(event)
                if saved_event_id:
                    self.stats['events_count'] += 1

                # 处理市场
                markets = event.get('markets', [])

                # 1. 应用安全交易检查
                safe_markets = self.filter_tradeable_markets(markets)

                # 2. 只处理通过安全检查的市场
                for market in safe_markets:
                    market_question = market.get('question', '')[:50]
                    is_active = (market.get('active', False) and
                               market.get('closed', False) == False and
                               market.get('archived', False) == False)

                    accepting_orders = market.get('accepting_orders', False)

                    status = "🟢 活跃+安全" if is_active and accepting_orders else "🟡 活跃但需谨慎"
                    print(f"   {status} 市场: {market_question}... (接受订单: {accepting_orders})")

                    # 更新统计
                    if is_active and accepting_orders:
                        self.stats['active_markets_count'] += 1

                    # 保存市场和代币
                    if self.save_market_and_tokens(market, saved_event_id):
                        # 获取token价格历史（CLOB API已修复）
                        self.fetch_and_save_token_prices(market)

                time.sleep(0.5)  # 事件间延迟

            except Exception as e:
                print(f"   ❌ 事件处理失败: {e}")
                self.stats['errors'].append(f"事件处理: {str(e)}")

        # 4. 输出统计
        self.print_summary()
        return True

    def fetch_and_save_token_prices(self, market: Dict):
        """获取市场所有token的价格历史（批量缓存优化）"""
        try:
            clob_token_ids = market.get('clobTokenIds', [])

            # 确保clobTokenIds是列表格式
            if isinstance(clob_token_ids, str):
                try:
                    clob_token_ids = json.loads(clob_token_ids)
                except:
                    clob_token_ids = [clob_token_ids] if clob_token_ids else []

            if not clob_token_ids:
                return

            logger.info(f"      📈 批量获取 {len(clob_token_ids)} 个token的价格历史...")

            # 1. 批量获取价格历史（自动处理缓存）
            price_results = self.batch_fetch_price_history(clob_token_ids)

            # 2. 保存所有成功获取的数据
            total_records = 0
            successful_tokens = 0

            for token_id, price_data in price_results.items():
                if price_data:
                    # 禁用price_history存储以节省空间，改为实时API调用
                    # self.save_price_history(price_data)
                    total_records += len(price_data)
                    successful_tokens += 1
                    logger.debug(f"         ✅ {token_id[:16]}... {len(price_data)} 条记录 (仅内存缓存)")
                else:
                    logger.debug(f"         ⚠️ {token_id[:16]}... 无数据")

            # 3. 缓存市场状态
            self.cache_market_status(market)

            logger.info(f"      📊 价格获取完成: {successful_tokens}/{len(clob_token_ids)} 成功, {total_records} 条记录")

            # 4. 更新统计
            self.stats['price_records'] += total_records

        except Exception as e:
            logger.error(f"      ❌ 批量价格获取失败: {e}")
            self.stats['errors'].append(f"批量价格获取: {str(e)}")

    def print_summary(self):
        """打印统计摘要"""
        end_time = datetime.now(timezone.utc)
        duration = (end_time - self.stats['start_time']).total_seconds()

        print("\n" + "=" * 60)
        print("🎉 数据收集完成！")
        print("=" * 60)
        print(f"⏱️  耗时: {duration:.2f}秒")
        print(f"📊 数据统计:")
        print(f"   🎯 事件: {self.stats['events_count']}")
        print(f"   📈 市场: {self.stats['markets_count']} (活跃: {self.stats['active_markets_count']})")
        print(f"   🪙 代币: {self.stats['tokens_count']}")
        print(f"   💰 价格记录: {self.stats['price_records']:,}")

        # 缓存性能统计
        if self.cache:
            total_requests = self.stats['cache_hits'] + self.stats['cache_misses']
            hit_rate = (self.stats['cache_hits'] / total_requests * 100) if total_requests > 0 else 0
            print(f"🚀 缓存性能:")
            print(f"   💰 缓存命中: {self.stats['cache_hits']}")
            print(f"   🔍 缓存未命中: {self.stats['cache_misses']}")
            print(f"   📊 命中率: {hit_rate:.1f}%")

            # 获取Redis统计
            cache_stats = self.cache.get_stats()
            if cache_stats.get('redis_connected'):
                print(f"   🗄️  Redis内存使用: {cache_stats.get('redis_memory_used', 'N/A')}")
                print(f"   🔑 Redis键数量: {cache_stats.get('redis_keys_count', 'N/A')}")

        # API限流统计
        rate_limit_stats = self.rate_limiter.get_stats()
        if rate_limit_stats:
            print(f"\n🚦 API限流统计:")
            for api_type, stats in rate_limit_stats.items():
                if float(stats['utilization'].rstrip('%')) > 0:  # 只显示有使用的API
                    print(f"   📊 {api_type}: {stats['current_count']}/{stats['limit']} "
                          f"({stats['utilization']}, 窗口: {stats['window_elapsed']})")

        if self.stats['errors']:
            print(f"❌ 错误数量: {len(self.stats['errors'])}")
            for error in self.stats['errors'][:3]:
                print(f"   • {error}")

def main():
    """主函数"""
    logger.info("🚀 启动Polymarket数据收集器V3 - 全量数据收集模式")
    logger.info("=" * 60)

    # 正式模式：处理所有事件（不限制数量）
    collector = PolymarketDataCollectorV3(test_mode=False)

    # 初始化数据库
    if not collector.init_database():
        logger.error("❌ 数据库初始化失败，退出")
        return

    # 开始数据收集
    logger.info("🔄 开始全量数据收集...")
    success = collector.collect_full_data()

    if success:
        logger.info("\n🎉 全量数据收集成功！")

        # 保存收集统计
        stats_to_save = {
            'collection_type': 'full_test',
            'events_count': collector.stats['events_count'],
            'markets_count': collector.stats['markets_count'],
            'active_markets_count': collector.stats['active_markets_count'],
            'tokens_count': collector.stats['tokens_count'],
            'price_records': collector.stats['price_records'],
            'trades_count': 0,
            'start_time': collector.stats['start_time'],
            'end_time': datetime.now(timezone.utc),
            'success': True,
            'error_message': '; '.join(collector.stats['errors'])
        }

        collector.db.save_collection_stats(stats_to_save)
        logger.info("📊 收集统计已保存到数据库")

    else:
        logger.error("\n❌ 全量数据收集失败")
        if collector.stats['errors']:
            logger.error("错误详情:")
            for error in collector.stats['errors']:
                logger.error(f"   • {error}")

    logger.info(f"📝 详细日志已保存到: {log_file}")

if __name__ == "__main__":
    main()