#!/usr/bin/env python3
"""
缓存管理器
支持Redis和内存缓存的混合模式
"""

import json
import logging
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class CacheManager:
    """缓存管理器（支持Redis + 内存混合）"""

    def __init__(self, use_redis=True):
        """初始化缓存管理器"""
        self.use_redis = use_redis
        self.memory_cache = {}  # 内存缓存
        self.cache_timestamps = {}  # 内存缓存时间戳

        # 配置过期时间（秒）
        self.ttl_config = {
            'token_price': 3600,        # 价格数据1小时
            'market_status': 1800,       # 状态数据30分钟
            'arbitrage_opportunity': 300, # 套利机会5分钟
            'event_prices': 3600,        # 事件价格1小时
        }

        # Redis客户端
        self.redis_client = None
        if self.use_redis:
            self._init_redis()

    def _init_redis(self):
        """初始化Redis连接"""
        try:
            import redis
            self.redis_client = redis.Redis(
                host=os.getenv('REDIS_HOST', 'localhost'),
                port=int(os.getenv('REDIS_PORT', '6379')),
                password=os.getenv('REDIS_PASSWORD', None),
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )

            # 测试连接
            self.redis_client.ping()
            logger.info("✅ Redis连接成功")

        except Exception as e:
            logger.warning(f"⚠️ Redis连接失败，使用内存缓存: {e}")
            self.redis_client = None

    def _get_cache_key(self, category: str, identifier: str) -> str:
        """生成缓存键"""
        return f"{category}:{identifier}"

    def _get_ttl(self, category: str) -> int:
        """获取过期时间"""
        return self.ttl_config.get(category, 300)

    def _update_memory_cache(self, key: str, data: Any, ttl: int):
        """更新内存缓存"""
        self.memory_cache[key] = data
        self.cache_timestamps[key] = datetime.utcnow().timestamp()

        # 简单的过期清理（延迟清理）
        self._cleanup_memory_cache()

    def _is_memory_cache_expired(self, key: str, ttl: int) -> bool:
        """检查内存缓存是否过期"""
        if key not in self.cache_timestamps:
            return True

        age = datetime.utcnow().timestamp() - self.cache_timestamps[key]
        return age > ttl

    def _cleanup_memory_cache(self):
        """清理过期的内存缓存（每100次调用执行一次）"""
        import random

        # 只有1%概率执行清理，避免频繁检查
        if random.random() < 0.01:
            current_time = datetime.utcnow().timestamp()
            expired_keys = []

            for key, timestamp in self.cache_timestamps.items():
                category = key.split(':')[0]
                ttl = self._get_ttl(category)
                if current_time - timestamp > ttl:
                    expired_keys.append(key)

            for key in expired_keys:
                if key in self.memory_cache:
                    del self.memory_cache[key]
                if key in self.cache_timestamps:
                    del self.cache_timestamps[key]

            if expired_keys:
                logger.debug(f"清理过期内存缓存: {len(expired_keys)} 项")

    def set(self, category: str, identifier: str, data: Any, ttl: int = None) -> bool:
        """设置缓存"""
        key = self._get_cache_key(category, identifier)
        if ttl is None:
            ttl = self._get_ttl(category)

        try:
            if self.redis_client and self.redis_client.ping():
                # 使用Redis
                import json
                cache_data = {
                    'data': data,
                    'timestamp': datetime.utcnow().isoformat()
                }
                self.redis_client.setex(key, ttl, json.dumps(cache_data))
                return True
            else:
                # 使用内存缓存
                self._update_memory_cache(key, data, ttl)
                return True
        except Exception as e:
            logger.error(f"缓存设置失败 {key}: {e}")
            return False

    def get(self, category: str, identifier: str) -> Optional[Any]:
        """获取缓存"""
        key = self._get_cache_key(category, identifier)
        ttl = self._get_ttl(category)

        try:
            # 优先从Redis获取
            if self.redis_client and self.redis_client.ping():
                data = self.redis_client.get(key)
                if data:
                    parsed = json.loads(data)
                    # 同时更新内存缓存作为备份
                    self._update_memory_cache(key, parsed['data'], ttl)
                    return parsed['data']
            else:
                # 从内存缓存获取
                if key in self.memory_cache and not self._is_memory_cache_expired(key, ttl):
                    return self.memory_cache[key]

            return None
        except Exception as e:
            logger.error(f"缓存获取失败 {key}: {e}")
            return None

    def delete(self, category: str, identifier: str) -> bool:
        """删除缓存"""
        key = self._get_cache_key(category, identifier)

        try:
            success = True

            # 从Redis删除
            if self.redis_client and self.redis_client.ping():
                self.redis_client.delete(key)

            # 从内存缓存删除
            if key in self.memory_cache:
                del self.memory_cache[key]
            if key in self.cache_timestamps:
                del self.cache_timestamps[key]

            return success
        except Exception as e:
            logger.error(f"缓存删除失败 {key}: {e}")
            return False

    def batch_set(self, updates: List[Dict]) -> int:
        """批量设置缓存"""
        success_count = 0

        try:
            if self.redis_client and self.redis_client.ping():
                # 使用Redis批量操作
                with self.redis_client.pipeline() as pipe:
                    current_time = datetime.utcnow().isoformat()

                    for update in updates:
                        category = update['category']
                        identifier = update['identifier']
                        data = update['data']
                        key = self._get_cache_key(category, identifier)
                        ttl = self._get_ttl(category)

                        cache_data = {
                            'data': data,
                            'timestamp': current_time
                        }
                        pipe.setex(key, ttl, json.dumps(cache_data))

                    pipe.execute()
                    success_count = len(updates)
            else:
                # 使用内存缓存
                for update in updates:
                    category = update['category']
                    identifier = update['identifier']
                    data = update['data']
                    ttl = self._get_ttl(category)
                    key = self._get_cache_key(category, identifier)

                    self._update_memory_cache(key, data, ttl)
                    success_count += 1

            return success_count

        except Exception as e:
            logger.error(f"批量缓存设置失败: {e}")
            return 0

    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        stats = {
            'redis_enabled': self.redis_client is not None,
            'memory_cache_size': len(self.memory_cache),
            'memory_timestamps_size': len(self.cache_timestamps)
        }

        if self.redis_client:
            try:
                info = self.redis_client.info()
                stats['redis_connected'] = True
                stats['redis_memory'] = info.get('used_memory_human', 'N/A')
                stats['redis_keys'] = info.get('db0', {}).get('keys', 0)
            except:
                stats['redis_connected'] = False
        else:
            stats['redis_connected'] = False

        return stats

# 单例模式
_cache_manager = None

def get_cache_manager() -> CacheManager:
    """获取缓存管理器单例"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager(use_redis=True)
    return _cache_manager

# 便捷函数
def cache_token_price(token_id: str, price: float, metadata: Dict = None) -> bool:
    """缓存代币价格"""
    manager = get_cache_manager()
    data = {'price': price}
    if metadata:
        data['metadata'] = metadata
    return manager.set('token_price', token_id, data)

def get_token_price(token_id: str) -> Optional[Dict]:
    """获取代币价格缓存"""
    manager = get_cache_manager()
    return manager.get('token_price', token_id)

def cache_market_status(condition_id: str, status: Dict) -> bool:
    """缓存市场状态"""
    manager = get_cache_manager()
    return manager.set('market_status', condition_id, status)

def get_market_status(condition_id: str) -> Optional[Dict]:
    """获取市场状态缓存"""
    manager = get_cache_manager()
    return manager.get('market_status', condition_id)

def cache_arbitrage_opportunity(opportunity_id: str, opportunity: Dict) -> bool:
    """缓存套利机会"""
    manager = get_cache_manager()
    return manager.set('arbitrage_opportunity', opportunity_id, opportunity)

def get_arbitrage_opportunities(opportunity_id: str = None) -> List[Dict]:
    """获取套利机会缓存"""
    manager = get_cache_manager()

    if opportunity_id:
        opp = manager.get('arbitrage_opportunity', opportunity_id)
        return [opp] if opp else []
    else:
        # 获取所有套利机会（需要实现keys方法）
        return []  # 需要Redis支持

def cache_event_prices(event_id: str, prices: Dict[str, float]) -> bool:
    """缓存事件价格"""
    manager = get_cache_manager()
    return manager.set('event_prices', event_id, prices)

def get_event_prices(event_id: str) -> Optional[Dict]:
    """获取事件价格缓存"""
    manager = get_cache_manager()
    return manager.get('event_prices', event_id)

# 兼容性方法 - 为了支持 full_data_collector.py 的调用方式
def cache_simple(key: str, data: Any, ttl: int = 3600) -> bool:
    """简单缓存方法 (key-value格式)"""
    manager = get_cache_manager()
    return manager.set('simple', key, data, ttl=ttl)

def get_simple(key: str) -> Optional[Any]:
    """简单获取方法"""
    manager = get_cache_manager()
    return manager.get('simple', key)

def cache_simple_batch(data_dict: Dict[str, Any], ttl: int = 3600) -> int:
    """批量简单缓存"""
    manager = get_cache_manager()
    updates = [
        {'category': 'simple', 'identifier': key, 'data': data, 'ttl': ttl}
        for key, data in data_dict.items()
    ]
    return manager.batch_set(updates)