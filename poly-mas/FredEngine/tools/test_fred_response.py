#!/usr/bin/env python3
"""
测试 FredSerieBaseResponse 和 FredSerieDataResponse
用于验证修复后的代码是否正常工作
"""

import sys
import os
from loguru import logger

# 添加路径以便导入模块
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(os.path.dirname(current_dir))
utils_dir = os.path.join(root_dir, 'utils')
if utils_dir not in sys.path:
    sys.path.append(utils_dir)

from search import (
    FredSerieDataAgency,
    FredSerieBaseResponse,
    FredSerieDataResponse,
    print_response_summary
)


def test_fred_serie_base_response():
    """测试 FredSerieBaseResponse - search_fred_release"""
    print("=" * 60)
    print("测试 1: search_fred_release (返回 FredSerieBaseResponse)")
    print("=" * 60)
    
    # 需要设置 FRED_API_KEY 环境变量
    api_key = os.getenv("FRED_API_KEY", "5e5971254a64707938c2e31a436b097a")
    
    try:
        search_client = FredSerieDataAgency(api_key=api_key)
        
        # 测试 search_fred_release - 应该返回 FredSerieBaseResponse
        response = search_client.search_fred_release(release_id="313")
        
        print(f"✓ 返回类型: {type(response).__name__}")
        print(f"✓ 是否为 FredSerieBaseResponse: {isinstance(response, FredSerieBaseResponse)}")
        print(f"✓ realtime_start: {response.realtime_start}")
        print(f"✓ realtime_end: {response.realtime_end}")
        print(f"✓ seriess 数量: {len(response.seriess)}")
        print(f"✓ results 数量: {len(response.results)}")
        
        if response.seriess:
            print(f"\n第一个 series:")
            serie = response.seriess[0]
            print(f"  - series_id: {serie.series_id}")
            print(f"  - title: {serie.title}")
            print(f"  - frequency: {serie.frequency}")
        
        print("\n完整响应摘要:")
        print_response_summary(response)
        print("\n✓ 测试通过: search_fred_release 正常工作\n")
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        logger.exception("详细错误信息:")
        return False


def test_fred_serie_data_response():
    """测试 FredSerieDataResponse - search_fred_data"""
    print("=" * 60)
    print("测试 2: search_fred_data (返回 FredSerieDataResponse)")
    print("=" * 60)
    
    api_key = os.getenv("FRED_API_KEY", "5e5971254a64707938c2e31a436b097a")
    
    try:
        search_client = FredSerieDataAgency(api_key=api_key)
        
        # 测试 search_fred_data - 应该返回 FredSerieDataResponse
        response = search_client.search_fred_data(series_id="STICKCPIXSHLTRM158SFRBATL")
        
        print(f"✓ 返回类型: {type(response).__name__}")
        print(f"✓ 是否为 FredSerieDataResponse: {isinstance(response, FredSerieDataResponse)}")
        print(f"✓ series_id: {response.series_id}")
        print(f"✓ query: {response.query}")
        print(f"✓ results 数量: {len(response.results)}")
        
        if response.results:
            print(f"\n第一个 result:")
            result = response.results[0]
            print(f"  - date: {result.date}")
            print(f"  - value: {result.value}")
            print(f"  - realtime_start: {result.realtime_start}")
        
        print("\n完整响应摘要:")
        print_response_summary(response)
        print("\n✓ 测试通过: search_fred_data 正常工作\n")
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        logger.exception("详细错误信息:")
        return False


def test_fred_releases():
    """测试 get_fred_releases - 返回 List[FredRelease]"""
    print("=" * 60)
    print("测试 3: get_fred_releases (返回 List[FredRelease])")
    print("=" * 60)
    
    api_key = os.getenv("FRED_API_KEY", "5e5971254a64707938c2e31a436b097a")
    
    try:
        search_client = FredSerieDataAgency(api_key=api_key)
        
        # 测试 get_fred_releases - 应该返回 List[FredRelease]
        response = search_client.get_fred_releases()
        
        print(f"✓ 返回类型: {type(response).__name__}")
        print(f"✓ 是否为列表: {isinstance(response, list)}")
        print(f"✓ releases 数量: {len(response)}")
        
        if response:
            print(f"\n前 3 个 release:")
            for i, release in enumerate(response[:3], 1):
                print(f"  {i}. release_id: {release.release_id}")
                print(f"     name: {release.name}")
                print(f"     notes: {release.notes[:50]}..." if len(release.notes) > 50 else f"     notes: {release.notes}")
        
        print("\n完整响应摘要:")
        print_response_summary(response)
        print("\n✓ 测试通过: get_fred_releases 正常工作\n")
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        logger.exception("详细错误信息:")
        return False


def test_error_handling():
    """测试错误处理 - 确保重试失败时不会报错"""
    print("=" * 60)
    print("测试 4: 错误处理 (模拟重试失败的情况)")
    print("=" * 60)
    
    api_key = os.getenv("FRED_API_KEY", "5e5971254a64707938c2e31a436b097a")
    
    try:
        search_client = FredSerieDataAgency(api_key=api_key)
        
        # 测试无效的 series_id - 应该返回 FredSerieDataResponse 对象而不是报错
        print("测试无效的 series_id...")
        response = search_client.search_fred_data(series_id="INVALID_SERIES_ID_12345")
        
        print(f"✓ 返回类型: {type(response).__name__}")
        print(f"✓ 是否为 FredSerieDataResponse: {isinstance(response, FredSerieDataResponse)}")
        print(f"✓ 没有抛出 'object has no attribute get' 错误")
        print(f"✓ series_id: {response.series_id}")
        print(f"✓ results 数量: {len(response.results)}")
        
        print("\n✓ 测试通过: 错误处理正常工作\n")
        return True
        
    except AttributeError as e:
        if "'FredSerieDataResponse' object has no attribute 'get'" in str(e):
            print(f"✗ 测试失败: 仍然存在 'object has no attribute get' 错误")
            logger.exception("详细错误信息:")
            return False
        else:
            raise
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        logger.exception("详细错误信息:")
        return False


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("Fred Engine 响应类型测试")
    print("=" * 60 + "\n")
    
    results = []
    
    # 运行所有测试
    # results.append(("search_fred_release", test_fred_serie_base_response()))
    # print(results)
    results.append(("search_fred_data", test_fred_serie_data_response()))
    # results.append(("get_fred_releases", test_fred_releases()))
    # results.append(("错误处理", test_error_handling()))
    
    # 汇总结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test_name:20s}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\n总计: {passed} 个通过, {failed} 个失败")
    print("=" * 60 + "\n")
    
    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

