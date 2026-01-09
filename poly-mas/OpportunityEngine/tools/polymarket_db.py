#!/usr/bin/env python3
"""
Polymarket PostgreSQL数据库操作封装
"""
import psycopg2
from psycopg2.extras import RealDictCursor
import psycopg2.pool
import os
from typing import Dict, List, Optional, Any
from contextlib import contextmanager
import json
from datetime import datetime, timezone, timedelta
import requests
import time
from pathlib import Path

# 加载 .env 文件
try:
    from dotenv import load_dotenv
    # 尝试从多个位置加载 .env 文件
    env_paths = [
        Path(__file__).parent.parent.parent / '.env',  # poly-mas/.env
        Path(__file__).parent.parent.parent.parent / '.env',  # 项目根目录/.env
        Path.cwd() / '.env',  # 当前工作目录/.env
    ]
    for env_path in env_paths:
        if env_path.exists():
            load_dotenv(env_path)
            print(f"✅ 已加载环境变量文件: {env_path}")
            break
except ImportError:
    # 如果没有安装 python-dotenv，只使用系统环境变量
    pass


class PolymarketPostgreSQLDB:
    """Polymarket PostgreSQL数据库操作类"""

    def __init__(self):
        """初始化数据库连接配置
        
        优先使用统一的 DB_* 配置变量（如果 DB_DIALECT 是 postgresql），
        否则回退到 POSTGRES_* 变量（向后兼容）
        """
        # 检查数据库类型
        db_dialect = os.getenv('DB_DIALECT', '').lower()
        
        # 优先使用统一的 DB_* 配置
        if db_dialect in ('postgresql', 'postgres'):
            password = os.getenv('DB_PASSWORD')
            if not password:
                raise ValueError(
                    'DB_PASSWORD 环境变量未设置。请在 .env 文件中设置 DB_PASSWORD（当 DB_DIALECT=postgresql 时）。'
                )
            port_str = os.getenv('DB_PORT', '5432')
            try:
                port = int(port_str)
            except ValueError:
                port = 5432
            self.config = {
                'host': os.getenv('DB_HOST', 'localhost'),
                'port': port,
                'user': os.getenv('DB_USER', 'postgres'),
                'password': password,
                'database': os.getenv('DB_NAME', 'polymarket_db')
            }
        else:
            # 向后兼容：使用 POSTGRES_* 变量
            postgres_password = os.getenv('POSTGRES_PASSWORD')
            if not postgres_password:
                raise ValueError(
                    '数据库配置未设置。请设置以下之一：\n'
                    '1. DB_DIALECT=postgresql 和 DB_PASSWORD（推荐）\n'
                    '2. POSTGRES_PASSWORD（向后兼容）'
                )
            port_str = os.getenv('POSTGRES_PORT', os.getenv('DB_PORT', '5432'))
            try:
                port = int(port_str)
            except ValueError:
                port = 5432
            self.config = {
                'host': os.getenv('POSTGRES_HOST', os.getenv('DB_HOST', 'localhost')),
                'port': port,
                'user': os.getenv('POSTGRES_USER', os.getenv('DB_USER', 'postgres')),
                'password': postgres_password,
                'database': os.getenv('POSTGRES_DB', os.getenv('DB_NAME', 'polymarket_db'))
            }
        self.connection_pool = None
        self._init_connection_pool()
        self._init_api_endpoints()

    def _init_connection_pool(self):
        """初始化连接池"""
        try:
            self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=10,
                **self.config
            )
            print("✅ PostgreSQL连接池初始化成功")
        except Exception as e:
            print(f"❌ PostgreSQL连接池初始化失败: {e}")
            raise

    @contextmanager
    def get_connection(self):
        """获取数据库连接的上下文管理器"""
        connection = None
        try:
            connection = self.connection_pool.getconn()
            yield connection
        except Exception as e:
            if connection:
                connection.rollback()
            raise e
        finally:
            if connection:
                self.connection_pool.putconn(connection)

    def save_event(self, event: Dict) -> str:
        """保存事件数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                event_id = str(event.get('id', ''))

                cursor.execute("""
                    INSERT INTO events
                    (event_id, title, description, start_date, end_date)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (event_id) DO UPDATE SET
                        title = EXCLUDED.title,
                        description = EXCLUDED.description,
                        start_date = EXCLUDED.start_date,
                        end_date = EXCLUDED.end_date,
                        updated_at = CURRENT_TIMESTAMP
                    RETURNING event_id
                """, (
                    event_id,
                    event.get('title', ''),
                    event.get('description', ''),
                    event.get('start_date'),
                    event.get('end_date')
                ))

                conn.commit()
                return event_id

        except Exception as e:
            print(f"❌ 事件保存失败: {e}")
            return ''

    def save_market_and_tokens(self, market: Dict, event_id: str) -> bool:
        """保存市场和代币数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                # 判断市场状态
                is_active = (market.get('active', False) and
                           market.get('closed', False) == False and
                           market.get('archived', False) == False)
                accepting_orders = market.get('accepting_orders', False)

                # 保存市场
                condition_id = market.get('conditionId', '')
                cursor.execute("""
                    INSERT INTO markets
                    (condition_id, event_id, question, description, active, closed,
                     accepting_orders, end_date, outcome)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (condition_id) DO UPDATE SET
                        event_id = EXCLUDED.event_id,
                        question = EXCLUDED.question,
                        description = EXCLUDED.description,
                        active = EXCLUDED.active,
                        closed = EXCLUDED.closed,
                        accepting_orders = EXCLUDED.accepting_orders,
                        end_date = EXCLUDED.end_date,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    condition_id,
                    event_id,
                    market.get('question', ''),
                    market.get('description', ''),
                    market.get('active', False),
                    market.get('closed', False),
                    market.get('accepting_orders', True),
                    market.get('endDate', ''),
                    ''  # outcome暂时为空
                ))

                # 保存代币
                clob_token_ids = market.get('clobTokenIds', [])
                outcomes = market.get('outcomes', [])

                # 确保数据类型正确
                if isinstance(clob_token_ids, str):
                    try:
                        clob_token_ids = json.loads(clob_token_ids)
                    except:
                        clob_token_ids = [clob_token_ids] if clob_token_ids else []

                if isinstance(outcomes, str):
                    try:
                        outcomes = json.loads(outcomes)
                    except:
                        outcomes = [outcomes] if outcomes else []

                # 解析价格数据
                outcome_prices = []
                try:
                    outcome_prices_str = market.get('outcomePrices', '[]')
                    if isinstance(outcome_prices_str, str):
                        outcome_prices = json.loads(outcome_prices_str)
                    else:
                        outcome_prices = outcome_prices_str
                except:
                    outcome_prices = []

                for i, (token_id, outcome) in enumerate(zip(clob_token_ids, outcomes)):
                    price = 0.0
                    if i < len(outcome_prices):
                        try:
                            price = float(outcome_prices[i])
                        except:
                            price = 0.0

                    cursor.execute("""
                        INSERT INTO tokens
                        (token_id, condition_id, outcome, price)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (token_id) DO UPDATE SET
                            condition_id = EXCLUDED.condition_id,
                            outcome = EXCLUDED.outcome,
                            price = EXCLUDED.price,
                            updated_at = CURRENT_TIMESTAMP
                    """, (
                        token_id,
                        condition_id,
                        outcome,
                        price
                    ))

                conn.commit()
                return True

        except Exception as e:
            print(f"❌ 市场/代币保存失败: {e}")
            return False

    def save_price_history(self, price_data: List[Dict]) -> int:
        """保存价格历史数据，返回新增数量"""
        if not price_data:
            return 0

        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                # 使用 INSERT ON CONFLICT DO NOTHING 来避免重复
                insert_data = [
                    (p['token_id'], p['timestamp'], p['price'])
                    for p in price_data
                ]

                cursor.executemany("""
                    INSERT INTO price_history
                    (token_id, timestamp, price)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (token_id, timestamp) DO NOTHING
                """, insert_data)

                new_count = cursor.rowcount
                conn.commit()
                return new_count

        except Exception as e:
            print(f"❌ 价格历史保存失败: {e}")
            return 0

    def save_trades(self, trades_data: List[Dict]) -> int:
        """保存交易数据"""
        if not trades_data:
            return 0

        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                insert_data = [
                    (
                        trade.get('id'),
                        trade.get('condition_id', trade.get('market', '')),
                        trade.get('assetId', trade.get('token_id', '')),
                        trade.get('price'),
                        trade.get('size'),
                        trade.get('side'),
                        trade.get('maker', ''),
                        trade.get('taker', ''),
                        trade.get('timestamp') or trade.get('matchTime')
                    )
                    for trade in trades_data
                ]

                cursor.executemany("""
                    INSERT INTO trades
                    (id, condition_id, token_id, price, size, side, maker, taker, timestamp)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        condition_id = EXCLUDED.condition_id,
                        token_id = EXCLUDED.token_id,
                        price = EXCLUDED.price,
                        size = EXCLUDED.size,
                        side = EXCLUDED.side,
                        maker = EXCLUDED.maker,
                        taker = EXCLUDED.taker,
                        timestamp = EXCLUDED.timestamp
                """, insert_data)

                trades_count = cursor.rowcount
                conn.commit()
                return trades_count

        except Exception as e:
            print(f"❌ 交易数据保存失败: {e}")
            return 0

    def get_latest_price_timestamp(self, token_id: str) -> Optional[int]:
        """获取token的最新价格时间戳"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute("""
                    SELECT MAX(timestamp) FROM price_history WHERE token_id = %s
                """, (token_id,))

                result = cursor.fetchone()
                return result[0] if result and result[0] else None

        except Exception as e:
            print(f"⚠️ 获取最新时间戳失败: {e}")
            return None

    def get_active_markets(self, limit: int = None) -> List[Dict]:
        """获取活跃市场列表"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                sql = """
                    SELECT
                        m.condition_id,
                        m.question,
                        m.end_date,
                        e.title as event_title,
                        COUNT(t.token_id) as token_count,
                        MAX(CASE WHEN t.outcome = 'Yes' THEN t.price END) as yes_price,
                        MAX(CASE WHEN t.outcome = 'No' THEN t.price END) as no_price
                    FROM markets m
                    LEFT JOIN events e ON m.event_id = e.event_id
                    LEFT JOIN tokens t ON m.condition_id = t.condition_id
                    WHERE m.active = TRUE
                    GROUP BY m.condition_id, m.question, m.end_date, e.title
                    ORDER BY m.end_date ASC
                """

                if limit:
                    sql += f" LIMIT {limit}"

                cursor.execute(sql)
                return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            print(f"❌ 获取活跃市场失败: {e}")
            return []

    def get_token_price_history(self, token_id: str, limit: int = 100) -> List[Dict]:
        """获取token价格历史"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                cursor.execute("""
                    SELECT token_id, timestamp, price, created_at
                    FROM price_history
                    WHERE token_id = %s
                    ORDER BY timestamp DESC
                    LIMIT %s
                """, (token_id, limit))

                return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            print(f"❌ 获取价格历史失败: {e}")
            return []

    def save_collection_stats(self, stats: Dict):
        """保存收集统计"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO collection_stats
                    (collection_type, events_count, markets_count, tokens_count,
                     price_records, trades_count, start_time, end_time, success, error_message)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    stats.get('collection_type', 'unknown'),
                    stats.get('events_count', 0),
                    stats.get('markets_count', 0),
                    stats.get('tokens_count', 0),
                    stats.get('price_records', 0),
                    stats.get('trades_count', 0),
                    stats.get('start_time'),
                    stats.get('end_time'),
                    stats.get('success', True),
                    stats.get('error_message')
                ))

                conn.commit()

        except Exception as e:
            print(f"❌ 统计保存失败: {e}")

    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                return result[0] == 1
        except Exception as e:
            print(f"❌ 数据库连接测试失败: {e}")
            return False

    def get_database_stats(self) -> Dict:
        """获取数据库统计信息"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                stats = {}

                # 表统计
                cursor.execute("SELECT COUNT(*) as count FROM events")
                stats['events'] = cursor.fetchone()['count']

                cursor.execute("SELECT COUNT(*) as count FROM markets WHERE active = TRUE")
                stats['active_markets'] = cursor.fetchone()['count']

                cursor.execute("SELECT COUNT(*) as count FROM tokens")
                stats['tokens'] = cursor.fetchone()['count']

                cursor.execute("SELECT COUNT(*) as count FROM price_history")
                stats['price_records'] = cursor.fetchone()['count']

                cursor.execute("SELECT COUNT(*) as count FROM trades")
                stats['trades'] = cursor.fetchone()['count']

                # 最近更新时间
                cursor.execute("""
                    SELECT MAX(created_at) as last_update FROM collection_stats
                    WHERE success = TRUE
                """)
                last_update = cursor.fetchone()['last_update']
                stats['last_collection_update'] = str(last_update) if last_update else None

                return stats

        except Exception as e:
            print(f"❌ 获取数据库统计失败: {e}")
            return {}

    # ========== 机会检测查询方法 ==========

    def search_events(self, query: str, limit: int = 10) -> List[Dict]:
        """搜索事件"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                sql = """
                    SELECT
                        e.event_id,
                        e.title,
                        e.description,
                        e.start_date,
                        e.end_date,
                        COUNT(DISTINCT m.condition_id) as market_count
                    FROM events e
                    LEFT JOIN markets m ON e.event_id = m.event_id AND m.active = TRUE
                    WHERE e.title ILIKE %s OR e.description ILIKE %s
                    GROUP BY e.event_id, e.title, e.description, e.start_date, e.end_date
                    ORDER BY market_count DESC
                    LIMIT %s
                """

                cursor.execute(sql, (f"%{query}%", f"%{query}%", limit))
                return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            print(f"❌ 搜索事件失败: {e}")
            return []

    def get_markets_by_event(self, event_id: str, limit: int = 10) -> List[Dict]:
        """根据事件ID获取市场列表"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                sql = """
                    SELECT
                        m.condition_id,
                        m.question,
                        m.description,
                        m.active,
                        m.end_date,
                        COUNT(t.token_id) as token_count
                    FROM markets m
                    LEFT JOIN tokens t ON m.condition_id = t.condition_id
                    WHERE m.active = TRUE
                    AND m.event_id = %s
                    GROUP BY m.condition_id, m.question, m.description, m.active, m.end_date
                    ORDER BY m.condition_id
                    LIMIT %s
                """

                cursor.execute(sql, (event_id, limit))
                return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            print(f"❌ 获取市场列表失败: {e}")
            return []

    def get_market_prices_dict(self, condition_ids: List[str] = None, limit: int = 10) -> Dict[str, Dict[str, float]]:
        """获取市场价格字典"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                if condition_ids:
                    placeholders = ','.join(['%s'] * len(condition_ids))
                    sql = f"""
                        SELECT
                            m.condition_id,
                            t.token_id,
                            t.outcome,
                            t.price
                        FROM markets m
                        LEFT JOIN tokens t ON m.condition_id = t.condition_id
                        WHERE m.condition_id IN ({placeholders})
                        ORDER BY m.condition_id, t.outcome
                    """
                    cursor.execute(sql, condition_ids)
                else:
                    sql = """
                        SELECT
                            m.condition_id,
                            t.token_id,
                            t.outcome,
                            t.price
                        FROM markets m
                        LEFT JOIN tokens t ON m.condition_id = t.condition_id
                        WHERE m.active = TRUE
                        ORDER BY m.condition_id, t.outcome
                        LIMIT %s
                    """
                    cursor.execute(sql, (limit * 2,))

                prices = {}
                for row in cursor.fetchall():
                    condition_id = row['condition_id']
                    if condition_id not in prices:
                        prices[condition_id] = {}
                    if row['outcome'] and row['price']:
                        prices[condition_id][row['outcome']] = float(row['price'])

                return prices

        except Exception as e:
            print(f"❌ 获取市场价格失败: {e}")
            return {}

    def get_order_book_data(self, condition_id: str, depth: int = 10) -> Optional[Dict]:
        """获取订单簿数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                # 获取token IDs
                cursor.execute("SELECT token_id FROM tokens WHERE condition_id = %s", (condition_id,))
                token_rows = cursor.fetchall()

                if not token_rows:
                    return None

                token_ids = [row['token_id'] for row in token_rows]

                placeholders = ','.join(['%s'] * len(token_ids))
                sql = f"""
                    SELECT token_id, bids, asks, timestamp
                    FROM orderbook_snapshots
                    WHERE token_id IN ({placeholders})
                    ORDER BY timestamp DESC
                    LIMIT %s
                """

                cursor.execute(sql, token_ids + [depth * len(token_ids)])
                results = cursor.fetchall()

                if results:
                    row = results[0]
                    return {
                        'condition_id': condition_id,
                        'token_id': row['token_id'],
                        'bids': json.loads(row['bids']) if row['bids'] else [],
                        'asks': json.loads(row['asks']) if row['asks'] else [],
                        'timestamp': str(row['timestamp']) if row['timestamp'] else None
                    }
                else:
                    return {
                        'condition_id': condition_id,
                        'token_id': token_ids[0] if token_ids else '',
                        'bids': [],
                        'asks': [],
                        'timestamp': None
                    }

        except Exception as e:
            print(f"❌ 获取订单簿失败: {e}")
            return None

    def get_price_history_list(self, condition_id: str, hours: int = 24, limit: int = 100) -> List[Dict]:
        """获取价格历史列表"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                start_time = int((datetime.now(timezone.utc) - timedelta(hours=hours)).timestamp())

                sql = """
                    SELECT
                        ph.token_id,
                        t.outcome,
                        ph.price,
                        ph.timestamp
                    FROM price_history ph
                    JOIN tokens t ON ph.token_id = t.token_id
                    WHERE t.condition_id = %s
                    AND ph.timestamp >= %s
                    ORDER BY ph.timestamp DESC
                    LIMIT %s
                """

                cursor.execute(sql, (condition_id, start_time, limit))

                if not cursor.fetchall():
                    return []

                cursor.execute(sql, (condition_id, start_time, limit))
                return [
                    {
                        'token_id': row['token_id'],
                        'outcome': row['outcome'],
                        'price': float(row['price']),
                        'timestamp': datetime.fromtimestamp(row['timestamp'], tz=timezone.utc).isoformat()
                    }
                    for row in cursor.fetchall()
                ]

        except Exception as e:
            print(f"❌ 获取价格历史失败: {e}")
            return []

    def get_yes_no_arbitrage(self, min_profit: float = 0.02, limit: int = 10) -> List[Dict]:
        """获取Yes/No套利机会"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                sql = """
                    SELECT
                        m.condition_id,
                        m.question,
                        t1.price as yes_price,
                        t2.price as no_price,
                        (t1.price + (1 - t2.price)) as total_implied,
                        (1 - (t1.price + (1 - t2.price))) as profit_margin
                    FROM markets m
                    JOIN tokens t1 ON m.condition_id = t1.condition_id AND t1.outcome = 'Yes'
                    JOIN tokens t2 ON m.condition_id = t2.condition_id AND t2.outcome = 'No'
                    WHERE m.active = TRUE
                    AND t1.price IS NOT NULL AND t2.price IS NOT NULL
                    AND ABS(1 - (t1.price + (1 - t2.price))) > %s
                    ORDER BY profit_margin DESC
                    LIMIT %s
                """

                cursor.execute(sql, (min_profit, limit))
                results = []

                for row in cursor.fetchall():
                    yes_price = float(row['yes_price'])
                    no_price = float(row['no_price'])
                    total_implied = yes_price + (1 - no_price)
                    profit_margin = abs(1 - total_implied)

                    results.append({
                        'condition_id': row['condition_id'],
                        'question': row['question'],
                        'yes_price': yes_price,
                        'no_price': no_price,
                        'total_implied': total_implied,
                        'profit_margin': profit_margin,
                        'expected_return': profit_margin / min(yes_price, 1 - no_price) if min(yes_price, 1 - no_price) > 0 else 0,
                        'type': 'yes_no_arbitrage'
                    })

                return results

        except Exception as e:
            print(f"❌ 查询Yes/No套利机会失败: {e}")
            return []

    def get_liquidity_arbitrage(self, max_tokens: int = 2, limit: int = 10) -> List[Dict]:
        """获取流动性套利机会（基于token数量和实际流动性）"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                sql = """
                    SELECT
                        m.condition_id,
                        m.question,
                        m.end_date,
                        COUNT(t.token_id) as token_count
                    FROM markets m
                    LEFT JOIN tokens t ON m.condition_id = t.condition_id
                    WHERE m.active = TRUE
                    GROUP BY m.condition_id, m.question, m.end_date
                    HAVING COUNT(t.token_id) <= %s
                    ORDER BY COUNT(t.token_id) ASC
                    LIMIT %s
                """

                cursor.execute(sql, (max_tokens, limit))
                results = []

                for row in cursor.fetchall():
                    token_count = int(row['token_count'])
                    condition_id = row['condition_id']

                    # 计算流动性分数（基于token数量）
                    liquidity_score = max(0, (3 - token_count) / 3)

                    # 获取价格历史数据点数量
                    price_history = self.fetch_price_history_by_condition(condition_id, hours=24)
                    data_points = sum(len(prices) for prices in price_history.values())

                    # 计算价格波动率
                    price_volatility = 0.0
                    all_prices = []
                    for prices in price_history.values():
                        all_prices.extend([p['price'] for p in prices if p.get('price', 0) > 0])

                    if len(all_prices) > 1:
                        import statistics
                        price_std = statistics.stdev(all_prices)
                        price_mean = statistics.mean(all_prices)
                        if price_mean > 0:
                            price_volatility = price_std / price_mean

                    # 计算距离到期时间
                    hours_to_end = float('inf')
                    if row['end_date']:
                        try:
                            from datetime import datetime, timezone
                            end_date = datetime.fromisoformat(row['end_date'].replace('Z', '+00:00'))
                            hours_to_end = max(0, (end_date - datetime.now(timezone.utc)).total_seconds() / 3600)
                        except:
                            pass

                    # 预期收益基于流动性和波动率
                    expected_return = liquidity_score * 0.1 * (1 + price_volatility)

                    results.append({
                        'condition_id': condition_id,
                        'question': row['question'],
                        'data_points': data_points,
                        'liquidity_score': liquidity_score,
                        'price_volatility': price_volatility,
                        'hours_to_end': hours_to_end,
                        'expected_return': expected_return,
                        'type': 'liquidity_arbitrage'
                    })

                return results

        except Exception as e:
            print(f"❌ 查询流动性机会失败: {e}")
            return []

    def get_inefficiency_arbitrage(self, limit: int = 10) -> List[Dict]:
        """获取效率偏差机会（基于价格波动）"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                sql = """
                    SELECT
                        m.condition_id,
                        m.question,
                        t.outcome,
                        t.price as current_price
                    FROM markets m
                    JOIN tokens t ON m.condition_id = t.condition_id
                    WHERE m.active = TRUE
                    AND t.price IS NOT NULL
                    AND t.price > 0.3 AND t.price < 0.7
                    ORDER BY m.condition_id, t.outcome
                    LIMIT %s
                """

                cursor.execute(sql, (limit * 2,))
                results = []
                processed = set()

                for row in cursor.fetchall():
                    condition_id = row['condition_id']
                    if condition_id in processed:
                        continue
                    processed.add(condition_id)

                    current_price = float(row['current_price'])

                    # 获取价格历史来计算波动率
                    price_history = self.fetch_price_history_by_condition(condition_id, hours=48)
                    all_prices = []
                    for prices in price_history.values():
                        all_prices.extend([p['price'] for p in prices if p.get('price', 0) > 0])

                    # 计算统计指标
                    if len(all_prices) > 1:
                        import statistics
                        avg_price = statistics.mean(all_prices)
                        price_std = statistics.stdev(all_prices) if len(all_prices) > 1 else 0.0
                        volatility_ratio = (price_std / avg_price) if avg_price > 0 else 0.0

                        # 如果当前价格偏离平均价格超过1个标准差，则认为是效率偏差
                        price_deviation = abs(current_price - avg_price)
                        if price_deviation > price_std:
                            expected_return = min(price_deviation / avg_price, 0.15)
                        else:
                            expected_return = 0.0
                    else:
                        avg_price = current_price
                        price_std = 0.0
                        volatility_ratio = 0.0
                        expected_return = 0.0

                    results.append({
                        'condition_id': condition_id,
                        'question': row['question'],
                        'outcome': row['outcome'],
                        'current_price': current_price,
                        'avg_price': avg_price,
                        'price_std': price_std,
                        'volatility_ratio': volatility_ratio,
                        'expected_return': expected_return,
                        'type': 'inefficiency_arbitrage'
                    })

                # 只返回有真正套利机会的结果
                return [r for r in results if r['expected_return'] > 0.01]

        except Exception as e:
            print(f"❌ 查询效率偏差机会失败: {e}")
            return []

    # ========== 在线API调用方法 ==========

    def _init_api_endpoints(self):
        """初始化API端点配置"""
        self.clob_api_base = "https://clob.polymarket.com"
        self.gamma_api_base = "https://gamma-api.polymarket.com"

        # 检查是否需要代理（用于外网API调用）
        self.use_proxy = os.getenv('USE_CLOUD_SERVICES', 'false').lower() == 'true'
        self.proxies = None
        if self.use_proxy:
            # 使用云服务器代理
            proxy_url = os.getenv('HTTP_PROXY', os.getenv('HTTPS_PROXY', ''))
            if proxy_url:
                self.proxies = {
                    'http': proxy_url,
                    'https': proxy_url
                }

    def _api_request(self, url: str, params: Dict = None, api_type: str = 'default') -> Optional[requests.Response]:
        """智能API请求，带限流控制和重试"""
        # API限流配置（基于官方文档: https://docs.poly-market.com/reference/rate-limits）
        # 限制是 per 10s，计算每个请求之间的最小间隔
        intervals = {
            # CLOB API - 1500 req/10s = 150 req/s = 6.67ms 间隔
            'clob_book': 0.01,          # 10ms (保守)

            # CLOB Price History - 1000 req/10s = 100 req/s = 10ms 间隔
            'clob_prices_history': 0.015,  # 15ms (保守)

            # CLOB Price - 1500 req/10s = 150 req/s
            'clob_price': 0.01,         # 10ms

            # CLOB Prices - 500 req/10s = 50 req/s = 20ms 间隔
            'clob_prices': 0.025,       # 25ms (保守)

            # GAMMA API - 4000 req/10s = 400 req/s
            'gamma_events': 0.005,      # 5ms
            'gamma_markets': 0.005,     # 5ms

            # Data API - 1000 req/10s = 100 req/s
            'data_api': 0.015,          # 15ms
        }

        interval = intervals.get(api_type, 0.1)  # 默认100ms
        time.sleep(interval)

        for attempt in range(2):
            try:
                response = requests.get(
                    url,
                    params=params,
                    proxies=self.proxies,
                    timeout=15
                )

                if response.status_code == 429:
                    if attempt == 0:
                        print(f"⚠️ API {api_type} 触发限流，等待10秒重试")
                        time.sleep(10)
                        continue
                    else:
                        print(f"❌ API {api_type} 限流重试失败")
                        return None

                response.raise_for_status()
                return response

            except Exception as e:
                if attempt == 0:
                    print(f"⚠️ API {api_type} 请求失败，快速重试: {e}")
                    time.sleep(1)
                else:
                    print(f"❌ API {api_type} 请求最终失败: {e}")
                    return None

        return None

    def fetch_order_book(self, token_id: str) -> Optional[Dict]:
        """从CLOB API获取订单簿数据

        Args:
            token_id: Token ID

        Returns:
            订单簿数据，包含bids和asks
        """
        try:
            url = f"{self.clob_api_base}/book"
            params = {'token_id': token_id}

            response = self._api_request(url, params, 'clob_book')

            if response and response.status_code == 200:
                data = response.json()

                # 转换price和size为float
                bids = []
                for bid in data.get('bids', []):
                    bids.append({
                        'price': float(bid.get('price', 0)),
                        'size': float(bid.get('size', 0))
                    })

                asks = []
                for ask in data.get('asks', []):
                    asks.append({
                        'price': float(ask.get('price', 0)),
                        'size': float(ask.get('size', 0))
                    })

                return {
                    'token_id': token_id,
                    'bids': bids,
                    'asks': asks,
                    'timestamp': int(time.time())
                }
            else:
                return {
                    'token_id': token_id,
                    'bids': [],
                    'asks': [],
                    'timestamp': int(time.time()),
                    'error': 'API request failed'
                }

        except Exception as e:
            print(f"❌ 获取订单簿失败 {token_id[:16]}: {e}")
            return {
                'token_id': token_id,
                'bids': [],
                'asks': [],
                'timestamp': int(time.time()),
                'error': str(e)
            }

    def fetch_price_history(self, token_id: str, interval: str = 'max',
                           start_ts: int = None, end_ts: int = None) -> List[Dict]:
        """从CLOB API获取价格历史

        Args:
            token_id: Token ID
            interval: 时间间隔 (1m, 1h, 6h, 1d, 1w, max)
            start_ts: 开始时间戳（毫秒）
            end_ts: 结束时间戳（毫秒）

        Returns:
            价格历史列表
        """
        try:
            url = f"{self.clob_api_base}/prices-history"
            params = {
                'market': token_id,
                'interval': interval
            }

            if start_ts:
                params['startTs'] = start_ts
            if end_ts:
                params['endTs'] = end_ts

            response = self._api_request(url, params, 'clob_prices_history')

            if response and response.status_code == 200:
                data = response.json()
                history = data.get('history', [])

                if history and isinstance(history, list):
                    formatted_prices = []
                    for price_point in history:
                        if isinstance(price_point, dict):
                            timestamp = price_point.get('t')
                            price = price_point.get('p')
                            if timestamp is not None and price is not None:
                                formatted_prices.append({
                                    'token_id': token_id,
                                    'timestamp': timestamp,
                                    'price': float(price)
                                })
                    return formatted_prices

            return []

        except Exception as e:
            print(f"❌ 获取价格历史失败 {token_id[:16]}: {e}")
            return []

    def get_tokens_by_condition(self, condition_id: str) -> List[Dict]:
        """根据condition_id获取所有tokens"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)

                cursor.execute("""
                    SELECT token_id, outcome, price
                    FROM tokens
                    WHERE condition_id = %s
                """, (condition_id,))

                return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            print(f"❌ 获取tokens失败: {e}")
            return []

    def fetch_order_book_by_condition(self, condition_id: str) -> Dict[str, Dict]:
        """根据condition_id获取所有tokens的订单簿

        Returns:
            {token_id: orderbook_data}字典
        """
        tokens = self.get_tokens_by_condition(condition_id)
        if not tokens:
            return {}

        result = {}
        for token in tokens:
            token_id = token['token_id']
            orderbook = self.fetch_order_book(token_id)
            result[token_id] = orderbook
            # _api_request中已经有10ms延迟，这里不需要额外延迟

        return result

    def fetch_price_history_by_condition(self, condition_id: str,
                                         hours: int = 24) -> Dict[str, List[Dict]]:
        """根据condition_id获取所有tokens的价格历史

        Returns:
            {token_id: price_history_list}字典
        """
        tokens = self.get_tokens_by_condition(condition_id)
        if not tokens:
            return {}

        # 计算时间范围（秒级时间戳）
        end_ts = int(time.time())
        start_ts = end_ts - (hours * 3600)

        result = {}
        for token in tokens:
            token_id = token['token_id']

            # 统一使用1d interval（经过测试最稳定）
            interval = '1d'

            price_history = self.fetch_price_history(
                token_id,
                interval=interval
            )

            # 本地过滤时间范围（API返回的是秒级时间戳）
            if price_history and start_ts:
                filtered_history = [
                    p for p in price_history
                    if p.get('timestamp', 0) >= start_ts
                ]
                result[token_id] = filtered_history
            else:
                result[token_id] = price_history

        return result

    def get_market_prices_from_api(self, condition_ids: List[str] = None,
                                   limit: int = 10) -> Dict[str, Dict[str, float]]:
        """从在线API获取实时市场价格

        Returns:
            {condition_id: {outcome: price}}字典
        """
        prices = {}

        if condition_ids:
            for condition_id in condition_ids[:limit]:
                try:
                    # 获取tokens
                    tokens = self.get_tokens_by_condition(condition_id)
                    if not tokens:
                        continue

                    condition_prices = {}
                    for token in tokens:
                        token_id = token['token_id']
                        outcome = token['outcome']

                        # 获取订单簿来计算中间价
                        orderbook = self.fetch_order_book(token_id)
                        if orderbook and orderbook.get('bids') and orderbook.get('asks'):
                            best_bid = orderbook['bids'][0].get('price', 0)
                            best_ask = orderbook['asks'][0].get('price', 0)
                            if best_bid > 0 and best_ask > 0:
                                mid_price = (best_bid + best_ask) / 2
                                condition_prices[outcome] = mid_price
                            elif best_bid > 0:
                                condition_prices[outcome] = best_bid
                            elif best_ask > 0:
                                condition_prices[outcome] = best_ask

                    if condition_prices:
                        prices[condition_id] = condition_prices
                    # _api_request中已经有延迟，这里不需要额外延迟

                except Exception as e:
                    print(f"⚠️ 获取市场实时价格失败 {condition_id[:16]}: {e}")
                    continue

        return prices

    def close(self):
        """关闭连接池"""
        if self.connection_pool:
            self.connection_pool.closeall()
            print("🔒 PostgreSQL连接池已关闭")


# 全局实例（延迟初始化，避免在导入时就要求配置数据库）
_polymarket_db_instance: Optional[PolymarketPostgreSQLDB] = None


def get_polymarket_db() -> PolymarketPostgreSQLDB:
    """
    获取数据库实例（懒加载）
    
    只有在第一次调用时才初始化数据库连接，避免在导入时就要求配置数据库。
    如果 POSTGRES_PASSWORD 未设置，会抛出 ValueError。
    """
    global _polymarket_db_instance
    if _polymarket_db_instance is None:
        _polymarket_db_instance = PolymarketPostgreSQLDB()
    return _polymarket_db_instance