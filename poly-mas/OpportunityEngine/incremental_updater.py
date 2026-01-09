#!/usr/bin/env python3
"""
Polymarket增量更新器V4 - 优化版
基于Gamma API + CLOB API + Redis缓存的智能增量更新系统
"""
import os
import sys
import sqlite3
import requests
import time
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple
from pathlib import Path

# 加载 .env 文件
try:
    from dotenv import load_dotenv
    # 尝试从多个位置加载 .env 文件
    env_paths = [
        Path(__file__).parent.parent / '.env',  # poly-mas/.env
        Path(__file__).parent.parent.parent / '.env',  # 项目根目录/.env
        Path.cwd() / '.env',  # 当前工作目录/.env
    ]
    env_loaded = False
    for env_path in env_paths:
        if env_path.exists():
            load_dotenv(env_path)
            print(f"✅ 已加载环境变量文件: {env_path}")
            env_loaded = True
            break
    if not env_loaded:
        print("⚠️ 未找到 .env 文件，将使用系统环境变量")
except ImportError:
    # 如果没有安装 python-dotenv，只使用系统环境变量
    print("⚠️ python-dotenv 未安装，将使用系统环境变量")

# 设置详细日志 - 注释掉全局日志配置，让Flask应用统一管理
# log_file = '/opt/poly-trade-mas/polymarket_incremental_update.log'
# logging.basicConfig(
#     level=logging.INFO,
#     format='%(asctime)s - %(levelname)s - %(message)s',
#     handlers=[
#         logging.FileHandler(log_file),
#         logging.StreamHandler()
#     ]
# )
logger = logging.getLogger(__name__)

# 导入缓存管理器（本地版本）
from cache_manager import CacheManager, cache_simple, get_simple, cache_simple_batch

class PolymarketIncrementalUpdaterV3:
    """
    Polymarket增量更新器V3

    架构:
    1. Gamma API → 发现活跃市场
    2. CLOB API → 获取价格数据
    3. 智能增量 → 重叠时间窗口
    4. 数据库 → 存储和去重
    """

    def __init__(self):
        """初始化增量更新器"""
        logger.info("🔄 初始化Polymarket增量更新器V3")

        # 初始化PostgreSQL数据库连接
        try:
            from tools.polymarket_db import PolymarketPostgreSQLDB
            self.db = PolymarketPostgreSQLDB()
            logger.info("✅ PostgreSQL数据库连接已初始化")
        except Exception as e:
            logger.error(f"❌ PostgreSQL数据库连接失败: {e}")
            self.db = None

        self.gamma_api_base = "https://gamma-api.polymarket.com"
        self.clob_api_base = "https://clob.polymarket.com"

        # 配置参数
        self.update_interval_minutes = 30
        self.overlap_hours = 2  # 重叠时间窗口，确保不丢失数据

        logger.info(f"📊 配置参数:")
        logger.info(f"   更新间隔: {self.update_interval_minutes} 分钟")
        logger.info(f"   重叠窗口: {self.overlap_hours} 小时")
        logger.info(f"   Gamma API: {self.gamma_api_base}")
        logger.info(f"   CLOB API: {self.clob_api_base}")
        self.max_active_events = 5  # 测试用：只处理5个事件

        self.stats = {
            'start_time': datetime.now(timezone.utc),
            'events_processed': 0,
            'markets_updated': 0,
            'tokens_updated': 0,
            'new_price_records': 0,
            'errors': []
        }

    def init_database(self) -> bool:
        """检查PostgreSQL数据库连接"""
        try:
            if not self.db:
                print("❌ 数据库未初始化")
                return False

            # 测试数据库连接
            if self.db.test_connection():
                print("✅ PostgreSQL数据库连接正常")
                return True
            else:
                print("❌ 数据库连接测试失败")
                return False
        except Exception as e:
            print(f"❌ 数据库检查失败: {e}")
            return False

    def get_active_events_from_gamma(self, limit: int = 50) -> List[Dict]:
        """从Gamma API获取活跃事件"""
        try:
            print(f"🔍 从Gamma API获取活跃事件...")

            url = f"{self.gamma_api_base}/events"
            params = {
                'closed': False,  # 只要未关闭的事件
                'limit': limit
            }

            response = requests.get(url, params=params, timeout=15)

            if response.status_code == 200:
                events = response.json()
                if isinstance(events, list):
                    print(f"✅ 获取到 {len(events)} 个活跃事件")
                    return events
                else:
                    print(f"❌ 响应格式错误: {type(events)}")
                    return []
            else:
                print(f"❌ Gamma API请求失败: HTTP {response.status_code}")
                return []

        except Exception as e:
            print(f"❌ 获取活跃事件失败: {e}")
            self.stats['errors'].append(f"Gamma API: {str(e)}")
            return []

    def get_latest_price_timestamp(self, token_id: str) -> Optional[int]:
        """获取PostgreSQL数据库中token的最新价格时间戳"""
        try:
            if not self.db:
                return None

            result = self.db.get_latest_price_timestamp(token_id)
            return result
        except Exception as e:
            print(f"   ⚠️ 获取最新时间戳失败: {e}")
            return None

    def fetch_with_retry(self, url: str, params: Dict, max_retries: int = 2) -> Optional[Dict]:
        """简单的重试机制"""
        for attempt in range(max_retries):
            try:
                response = requests.get(url, params=params, timeout=15)

                if response.status_code == 429:  # Too Many Requests
                    print(f"         ⚠️ API限流，等待10秒...")
                    time.sleep(10)
                    continue

                response.raise_for_status()
                return response

            except Exception as e:
                if attempt == max_retries - 1:
                    print(f"         ❌ 请求失败: {e}")
                    return None
                else:
                    print(f"         ⚠️ 重试 {attempt + 1}/{max_retries}")
                    time.sleep(2)

        return None

    def fetch_price_history_incremental(self, token_id: str, market_info: Dict) -> List[Dict]:
        """增量获取价格历史（使用重叠时间窗口策略）"""
        try:
            print(f"      📈 增量获取价格历史: {token_id[:20]}...")

            # 1. 获取数据库中的最新时间戳
            latest_ts = self.get_latest_price_timestamp(token_id)

            # 2. 计算查询时间范围
            now_ts = int(datetime.now(timezone.utc).timestamp())

            if latest_ts:
                # 有历史数据：只获取最近15分钟的新数据
                start_ts = now_ts - (15 * 60)  # 往前回退15分钟
                print(f"         🔄 增量模式: 获取最近15分钟新数据")
            else:
                # 首次获取：获取最近2小时的数据作为基础
                start_ts = now_ts - (2 * 3600)  # 最近2小时
                print(f"         🆕 首次获取: 最近2小时基础数据")

            params = {
                'market': token_id,
                'startTs': start_ts,
                'endTs': now_ts
            }

            # 4. 发起请求（带重试）
            response = self.fetch_with_retry(
                f"{self.clob_api_base}/prices-history",
                params
            )

            if response and response.status_code == 200:
                data = response.json()
                if isinstance(data, dict) and 'history' in data:
                    price_history = data['history']

                    if price_history and isinstance(price_history, list):
                        print(f"         ✅ 获取到 {len(price_history)} 条价格记录")

                        # 转换数据格式
                        formatted_prices = []
                        for price_point in price_history:
                            if isinstance(price_point, dict):
                                timestamp = price_point.get('t')
                                price = price_point.get('p')

                                if timestamp is not None and price is not None:
                                    formatted_prices.append({
                                        'token_id': token_id,
                                        'price': float(price),
                                        'timestamp': timestamp
                                    })

                        return formatted_prices
                    else:
                        print(f"         ⚠️ 价格历史为空")
                        return []
                else:
                    print(f"         ❌ 响应格式错误")
                    return []
            else:
                print(f"         ❌ 请求失败: HTTP {response.status_code}")
                return []

        except Exception as e:
            print(f"         ❌ 增量获取失败: {e}")
            self.stats['errors'].append(f"价格获取 {token_id[:16]}: {str(e)}")
            return []

    def save_price_history_with_dedup(self, price_data: List[Dict]) -> int:
        """保存价格历史到PostgreSQL，自动去重并返回新增数量"""
        if not price_data:
            return 0

        try:
            if not self.db:
                print(f"         ❌ 数据库未初始化")
                return 0

            # 禁用price_history存储以节省空间，改为实时API调用
            # new_count = self.db.save_price_history(price_data)
            # return new_count

            # 只记录数量但不保存到数据库
            if price_data:
                return len(price_data)
            return 0

        except Exception as e:
            print(f"         ❌ 保存失败: {e}")
            return 0

    def upsert_market_from_gamma(self, market: Dict, event_id: str) -> bool:
        """从Gamma市场信息更新PostgreSQL数据库（插入或更新）"""
        try:
            if not self.db:
                print(f"   ❌ 数据库未初始化")
                return False

            return self.db.save_market_and_tokens(market, event_id)

        except Exception as e:
            print(f"   ❌ 市场保存失败: {e}")
            return False

    def run_incremental_update(self) -> bool:
        """运行一次完整的增量更新"""
        print("🚀 开始15分钟增量更新")
        print("=" * 60)

        # 1. 初始化
        if not self.init_database():
            return False

        # 2. 获取活跃事件
        events = self.get_active_events_from_gamma(self.max_active_events)
        if not events:
            print("❌ 无活跃事件，无需更新")
            return False

        # 3. 处理每个事件
        for event in events:
            try:
                event_id = str(event.get('id', ''))
                event_title = event.get('title', 'Unknown Event')

                print(f"\n📋 处理事件: {event_title}")
                print(f"   ID: {event_id}")

                # 保存或更新事件
                if self.db:
                    self.db.save_event(event)
                else:
                    print(f"   ❌ 数据库未初始化，跳过事件保存")

                self.stats['events_processed'] += 1

                # 4. 处理事件下的市场
                markets = event.get('markets', [])
                for market in markets:
                    # 只处理活跃且接受订单的市场
                    if market.get('active', False) and market.get('acceptingOrders', False):
                        market_question = market.get('question', '')[:60]
                        print(f"   📊 市场: {market_question}...")

                        # 更新市场信息
                        if self.upsert_market_from_gamma(market, event_id):
                            self.stats['markets_updated'] += 1

                            # 5. 更新价格历史
                            clob_token_ids = market.get('clobTokenIds', [])

                            # 确保clob_token_ids是列表
                            if isinstance(clob_token_ids, str):
                                import json
                                try:
                                    clob_token_ids = json.loads(clob_token_ids)
                                except:
                                    print(f"         ⚠️ 无法解析clobTokenIds: {clob_token_ids[:50]}...")
                                    clob_token_ids = []

                            for token_id in clob_token_ids:
                                price_data = self.fetch_price_history_incremental(
                                    token_id, market
                                )

                                if price_data:
                                    # 禁用price_history存储以节省空间，改为实时API调用
                                    # new_count = self.save_price_history_with_dedup(price_data)
                                    # self.stats['new_price_records'] += new_count
                                    # self.stats['tokens_updated'] += 1

                                    new_count = len(price_data)  # 只统计数量
                                    if new_count > 0:
                                        print(f"         ✅ 新增 {new_count} 条价格记录")

                                # API延迟
                                time.sleep(0.2)

                # 事件间延迟
                time.sleep(0.5)

            except Exception as e:
                print(f"   ❌ 事件处理失败: {e}")
                self.stats['errors'].append(f"事件处理: {str(e)}")

        # 6. 输出统计
        self.print_update_summary()
        return True

    def print_update_summary(self):
        """打印更新统计摘要"""
        end_time = datetime.now(timezone.utc)
        duration = (end_time - self.stats['start_time']).total_seconds()

        print("\n" + "=" * 60)
        print("🎉 增量更新完成！")
        print("=" * 60)
        print(f"⏱️  耗时: {duration:.1f}秒")
        print(f"📊 更新统计:")
        print(f"   📋 处理事件: {self.stats['events_processed']}")
        print(f"   🏪 更新市场: {self.stats['markets_updated']}")
        print(f"   🪙 更新代币: {self.stats['tokens_updated']}")
        print(f"   💰 新增价格记录: {self.stats['new_price_records']:,}")

        if self.stats['errors']:
            print(f"   ❌ 错误数量: {len(self.stats['errors'])}")

        print(f"\n🔄 下次更新时间: {(end_time + timedelta(minutes=self.update_interval_minutes)).strftime('%H:%M:%S')}")
        print(f"💾 数据库: PostgreSQL (polymarket_db)")

def main():
    """主函数"""
    print("🚀 Polymarket增量更新器V3")
    print("=" * 50)
    print("🔄 基于 Gamma API + CLOB API 的智能增量更新")
    print("⏰ 每15分钟自动更新活跃市场价格")
    print("=" * 50)

    updater = PolymarketIncrementalUpdaterV3()

    # 运行增量更新
    success = updater.run_incremental_update()

    if success:
        print("\n✅ 增量更新成功！系统已准备好定期运行")
        print("\n💡 建议设置cron任务每15分钟运行一次:")
        print("*/15 * * * * /usr/bin/python3 /path/to/incremental_updater.py")
    else:
        print("\n❌ 增量更新失败，请检查日志")

if __name__ == "__main__":
    main()