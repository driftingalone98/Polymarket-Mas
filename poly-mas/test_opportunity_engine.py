#!/usr/bin/env python3
"""
OpportunityEngine 独立测试脚本
用于单独测试 OpportunityEngine 的功能
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

# 加载 .env 文件（如果存在）
try:
    from dotenv import load_dotenv
    env_file = PROJECT_ROOT / '.env'
    if env_file.exists():
        load_dotenv(env_file)
        print(f"✅ 已加载 .env 文件: {env_file}")
    else:
        print(f"⚠️  .env 文件不存在: {env_file}，将使用环境变量")
except ImportError:
    print("⚠️  python-dotenv 未安装，将使用系统环境变量")
    # 如果没有 dotenv，尝试手动读取 .env 文件
    env_file = PROJECT_ROOT / '.env'
    if env_file.exists():
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip().strip('"').strip("'")

from OpportunityEngine import DeepSearchAgent
from OpportunityEngine.utils.config import Config
from config import settings


def test_opportunity_engine(query: str = None):
    """
    测试 OpportunityEngine
    
    Args:
        query: 测试查询，如果不提供则使用默认查询
    """
    if query is None:
        query = "寻找2024年美国总统大选相关的套利机会"
    
    print(f"\n{'='*60}")
    print(f"开始测试 OpportunityEngine")
    print(f"{'='*60}")
    print(f"查询: {query}")
    print(f"{'='*60}\n")
    
    try:
        # 检查必需的配置
        required_configs = {
            'QUERY_ENGINE_API_KEY': settings.QUERY_ENGINE_API_KEY,
            'QUERY_ENGINE_MODEL_NAME': settings.QUERY_ENGINE_MODEL_NAME,
        }
        
        missing_configs = [key for key, value in required_configs.items() if not value]
        if missing_configs:
            print(f"❌ 缺少必需的配置: {', '.join(missing_configs)}")
            print(f"请在 poly-mas/.env 文件中设置这些配置")
            return
        
        print("✅ 配置检查通过")
        print(f"   LLM API Key: {'已设置' if required_configs['QUERY_ENGINE_API_KEY'] else '未设置'}")
        print(f"   LLM Model: {required_configs['QUERY_ENGINE_MODEL_NAME']}")
        print(f"   LLM Base URL: {settings.QUERY_ENGINE_BASE_URL or '(默认)'}")
        
        # 创建配置对象
        opportunity_config = Config(
            llm_api_key=settings.QUERY_ENGINE_API_KEY,
            llm_base_url=settings.QUERY_ENGINE_BASE_URL,
            llm_model_name=settings.QUERY_ENGINE_MODEL_NAME,
            db_host=settings.DB_HOST if hasattr(settings, 'DB_HOST') else None,
            db_port=settings.DB_PORT if hasattr(settings, 'DB_PORT') else 5432,
            db_user=settings.DB_USER if hasattr(settings, 'DB_USER') else None,
            db_password=settings.DB_PASSWORD if hasattr(settings, 'DB_PASSWORD') else None,
            db_name=settings.DB_NAME if hasattr(settings, 'DB_NAME') else None,
            db_charset=settings.DB_CHARSET if hasattr(settings, 'DB_CHARSET') else 'utf8mb4',
            output_dir="opportunity_engine_streamlit_reports",
            max_search_results_for_llm=0,  # 0表示不限制
            max_content_length=500000,
            max_reflections=2,
            save_intermediate_states=True,
        )
        
        print("\n✅ 配置对象创建成功")
        print(f"   数据库: {opportunity_config.db_host or '未配置'}")
        print(f"   输出目录: {opportunity_config.output_dir}")
        
        # 创建 Agent 实例
        print("\n正在初始化 OpportunityEngine Agent...")
        agent = DeepSearchAgent(opportunity_config)
        print("✅ Agent 初始化成功\n")
        
        # 执行研究
        print(f"开始执行研究: {query}")
        print("-" * 60)
        report = agent.research(query, save_report=True)
        
        # 显示结果
        print(f"\n{'='*60}")
        print("研究完成！")
        print(f"{'='*60}")
        
        # 统计信息
        search_count = sum(
            len(paragraph.research.search_history) 
            for paragraph in agent.state.paragraphs
        )
        
        print(f"\n📊 统计信息:")
        print(f"   段落数量: {len(agent.state.paragraphs)}")
        print(f"   搜索次数: {search_count}")
        print(f"   报告长度: {len(report)} 字符")
        
        # 显示报告预览
        print(f"\n📄 报告预览 (前500字符):")
        print("-" * 60)
        print(report[:500])
        if len(report) > 500:
            print("...")
        print("-" * 60)
        
        # 显示报告保存位置
        if hasattr(agent.state, 'query'):
            query_safe = "".join(c for c in agent.state.query if c.isalnum() or c in (' ', '-', '_')).rstrip()
            query_safe = query_safe.replace(' ', '_')[:30]
            print(f"\n💾 报告已保存到: {opportunity_config.output_dir}/")
        else:
            print(f"\n💾 报告已保存到: {opportunity_config.output_dir}/")
        
        return report
        
    except Exception as e:
        import traceback
        print(f"\n❌ 测试失败: {str(e)}")
        print("\n详细错误信息:")
        print(traceback.format_exc())
        return None


if __name__ == "__main__":
    # 可以从命令行参数获取查询
    test_opportunity_engine("2025年金价收盘价？")
    # if len(sys.argv) > 1:
    #     query = " ".join(sys.argv[1:])
    #     test_opportunity_engine(query)
    # else:
    #     # 使用默认查询或交互式输入
    #     print("OpportunityEngine 测试脚本")
    #     print("=" * 60)
    #     print("\n请输入要测试的查询（直接回车使用默认查询）:")
    #     user_query = input().strip()
        
    #     if user_query:
    #         test_opportunity_engine(user_query)
    #     else:
    #         test_opportunity_engine()

