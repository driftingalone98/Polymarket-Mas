#!/usr/bin/env python3
"""
统一预测脚本 - 调用 poly-mas 的 SingleEngineApp 中的 Agent
根据数据源类型调用对应的 Agent 进行预测

重构说明：
- 提取了通用的 agent 运行逻辑，消除代码重复
- 统一了配置管理和错误处理
- 保持了向后兼容性
- 状态更新通过 stdout 输出，Node.js 服务监听解析（无需 HTTP API）
"""

import sys
import os
import argparse
import json
import traceback
from pathlib import Path
from typing import Dict, Any, Callable, Optional, Tuple, List

# 添加 poly-mas 路径
POLYMAS_PATH = Path(__file__).resolve().parent.parent / 'poly-mas'
sys.path.insert(0, str(POLYMAS_PATH))

# 加载 poly-mas 的 .env 文件（如果存在）
try:
    from dotenv import load_dotenv
    env_file = POLYMAS_PATH / '.env'
    if env_file.exists():
        load_dotenv(env_file)
except ImportError:
    # 如果没有 dotenv，尝试手动读取 .env 文件
    env_file = POLYMAS_PATH / '.env'
    if env_file.exists():
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip().strip('"').strip("'")


# ==================== 状态更新输出（通过 stdout，Node.js 监听） ====================

def emit_status_update(
    run_id: int,
    agent_run_id: int,
    status: str,
    streamlit_url: Optional[str] = None,
    report: Optional[str] = None,
    news_count: Optional[int] = None
) -> None:
    """
    通过 stdout 输出状态更新（Node.js 服务监听解析）
    
    格式: [STATUS_UPDATE]<JSON>
    这样 Node.js 可以通过监听 stdout 来更新状态，无需 HTTP API
    """
    status_data = {
        "type": "status_update",
        "runId": run_id,
        "agentRunId": agent_run_id,
        "status": status,
    }
    
    if streamlit_url:
        status_data["streamlitUrl"] = streamlit_url
    if report:
        status_data["report"] = report
    if news_count is not None:
        status_data["newsCount"] = news_count
    
    # 输出到 stdout，Node.js 会监听并解析
    print(f"[STATUS_UPDATE]{json.dumps(status_data, ensure_ascii=False)}", flush=True)


def count_search_results(agent) -> int:
    """
    统计搜索/新闻数量
    
    统一的统计逻辑：遍历所有段落，统计每个段落的搜索历史数量
    """
    try:
        if not hasattr(agent, 'state') or not hasattr(agent.state, 'paragraphs'):
            return 0
        
        return sum(
            len(paragraph.research.search_history) 
            for paragraph in agent.state.paragraphs
            if hasattr(paragraph, 'research') and hasattr(paragraph.research, 'search_history')
        )
    except Exception:
        return 0


def validate_env_vars(required_vars: List[str], agent_name: str) -> None:
    """验证必需的环境变量是否存在"""
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        raise ValueError(
            f"缺少必需的环境变量: {', '.join(missing_vars)}。"
            f"请确保 poly-mas/.env 文件已正确配置。"
        )


def run_agent(
    agent_name: str,
    query: str,
    run_id: int,
    agent_run_id: int,
    create_config: Callable[[], Any],
    create_agent: Callable[[Any], Any],
    required_env_vars: List[str]
) -> Dict[str, Any]:
    """
    通用的 Agent 运行函数
    
    Args:
        agent_name: Agent 名称（用于日志和错误信息）
        query: 查询内容
        run_id: 运行记录ID
        agent_run_id: Agent运行记录ID
        create_config: 配置创建函数
        create_agent: Agent创建函数
        required_env_vars: 必需的环境变量列表
    
    Returns:
        包含 status, report, news_count 的字典
    """
    try:
        # 1. 验证环境变量
        validate_env_vars(required_env_vars, agent_name)
        
        # 2. 通过 stdout 输出状态更新（Node.js 监听）
        emit_status_update(run_id, agent_run_id, "running")
        
        # 3. 创建配置和 Agent
        config = create_config()
        agent = create_agent(config)
        
        # 4. 执行预测
        report = agent.research(query, save_report=True)
        
        # 5. 统计结果
        news_count = count_search_results(agent)
        
        # 6. 通过 stdout 输出完成状态（Node.js 监听）
        emit_status_update(
            run_id,
            agent_run_id,
            "completed",
            report=report,
            news_count=news_count
        )
        
        return {
            "status": "completed",
            "report": report,
            "news_count": news_count
        }
        
    except Exception as e:
        # 7. 错误处理：通过 stdout 输出失败状态（Node.js 监听）
        error_msg = f"{agent_name} 预测失败: {str(e)}"
        emit_status_update(
            run_id,
            agent_run_id,
            "failed",
            report=f"预测失败: {str(e)}"
        )
        raise RuntimeError(error_msg) from e


# ==================== 配置工厂函数 ====================

def create_fred_config():
    """创建 FredEngine 配置"""
    from FredEngine.utils.config import Settings as FredSettings
    from config import settings
    
    return FredSettings(
        QUERY_ENGINE_API_KEY=settings.QUERY_ENGINE_API_KEY,
        QUERY_ENGINE_BASE_URL=settings.QUERY_ENGINE_BASE_URL,
        QUERY_ENGINE_MODEL_NAME=settings.QUERY_ENGINE_MODEL_NAME,
        FRED_API_KEY=settings.FRED_API_KEY,
        OUTPUT_DIR="fred_engine_streamlit_reports",
        MAX_REFLECTIONS=2,
        SEARCH_CONTENT_MAX_LENGTH=20000,
    )


def create_nty_config():
    """创建 NtyEngine 配置"""
    from NtyEngine.utils.config import Settings as NtySettings
    from config import settings
    
    return NtySettings(
        QUERY_ENGINE_API_KEY=settings.QUERY_ENGINE_API_KEY,
        QUERY_ENGINE_BASE_URL=settings.QUERY_ENGINE_BASE_URL,
        QUERY_ENGINE_MODEL_NAME=settings.QUERY_ENGINE_MODEL_NAME,
        NTY_NEWS_API_KEY=settings.NTY_NEWS_API_KEY,
        TAVILY_API_KEY=settings.TAVILY_API_KEY,
        OUTPUT_DIR="nty_engine_streamlit_reports",
        MAX_REFLECTIONS=2,
        SEARCH_CONTENT_MAX_LENGTH=20000,
    )


def create_query_config():
    """创建 QueryEngine 配置"""
    from QueryEngine.utils.config import Settings as QuerySettings
    from config import settings
    
    return QuerySettings(
        QUERY_ENGINE_API_KEY=settings.QUERY_ENGINE_API_KEY,
        QUERY_ENGINE_BASE_URL=settings.QUERY_ENGINE_BASE_URL,
        QUERY_ENGINE_MODEL_NAME=settings.QUERY_ENGINE_MODEL_NAME,
        TAVILY_API_KEY=settings.TAVILY_API_KEY,
        OUTPUT_DIR="query_engine_streamlit_reports",
        MAX_REFLECTIONS=2,
        SEARCH_CONTENT_MAX_LENGTH=20000,
    )


def create_opportunity_config():
    """创建 OpportunityEngine 配置"""
    from OpportunityEngine.utils.config import Config
    from config import settings
    
    db_port = getattr(settings, 'DB_PORT', 5432)
    
    
    # 优先使用 POSTGRES_* 环境变量，如果没有则使用 DB_* 配置
    db_port = int(os.getenv('POSTGRES_PORT', os.getenv('POSTGRES_DB_PORT', db_port)))
    
    return Config(
        llm_api_key=settings.QUERY_ENGINE_API_KEY,
        llm_base_url=settings.QUERY_ENGINE_BASE_URL,
        llm_model_name=settings.QUERY_ENGINE_MODEL_NAME,
        db_host=os.getenv('POSTGRES_HOST', getattr(settings, 'DB_HOST', None)),
        db_port=db_port,
        db_user=os.getenv('POSTGRES_USER', getattr(settings, 'DB_USER', None)),
        db_password=os.getenv('POSTGRES_PASSWORD', getattr(settings, 'DB_PASSWORD', None)),
        db_name=os.getenv('POSTGRES_DB', getattr(settings, 'DB_NAME', None)),
        db_charset=getattr(settings, 'DB_CHARSET', 'utf8mb4'),
        output_dir="opportunity_engine_streamlit_reports",
        max_search_results_for_llm=0,
        max_content_length=500000,
        max_reflections=2,
        save_intermediate_states=True,
    )


# ==================== Agent 创建函数 ====================

def create_fred_agent(config):
    """创建 FredEngine Agent"""
    from FredEngine import DeepSearchAgent
    return DeepSearchAgent(config)


def create_nty_agent(config):
    """创建 NtyEngine Agent"""
    from NtyEngine import DeepSearchAgent
    return DeepSearchAgent(config)


def create_query_agent(config):
    """创建 QueryEngine Agent"""
    from QueryEngine import DeepSearchAgent
    return DeepSearchAgent(config)


def create_opportunity_agent(config):
    """创建 OpportunityEngine Agent"""
    from OpportunityEngine import DeepSearchAgent
    return DeepSearchAgent(config)


# ==================== Agent 运行函数（向后兼容） ====================

def run_fred_agent(query: str, run_id: int, agent_run_id: int) -> Dict[str, Any]:
    """运行 FredEngine Agent"""
    return run_agent(
        agent_name="FredEngine",
        query=query,
        run_id=run_id,
        agent_run_id=agent_run_id,
        create_config=create_fred_config,
        create_agent=create_fred_agent,
        required_env_vars=['QUERY_ENGINE_API_KEY', 'QUERY_ENGINE_MODEL_NAME', 'FRED_API_KEY']
    )


def run_nty_agent(query: str, run_id: int, agent_run_id: int) -> Dict[str, Any]:
    """运行 NtyEngine Agent"""
    return run_agent(
        agent_name="NtyEngine",
        query=query,
        run_id=run_id,
        agent_run_id=agent_run_id,
        create_config=create_nty_config,
        create_agent=create_nty_agent,
        required_env_vars=['QUERY_ENGINE_API_KEY', 'QUERY_ENGINE_MODEL_NAME', 'TAVILY_API_KEY', 'NTY_NEWS_API_KEY']
    )


def run_query_agent(query: str, run_id: int, agent_run_id: int) -> Dict[str, Any]:
    """运行 QueryEngine Agent"""
    return run_agent(
        agent_name="QueryEngine",
        query=query,
        run_id=run_id,
        agent_run_id=agent_run_id,
        create_config=create_query_config,
        create_agent=create_query_agent,
        required_env_vars=['QUERY_ENGINE_API_KEY', 'QUERY_ENGINE_MODEL_NAME', 'TAVILY_API_KEY']
    )


def run_opportunity_agent(query: str, run_id: int, agent_run_id: int) -> Dict[str, Any]:
    """运行 OpportunityEngine Agent"""
    return run_agent(
        agent_name="OpportunityEngine",
        query=query,
        run_id=run_id,
        agent_run_id=agent_run_id,
        create_config=create_opportunity_config,
        create_agent=create_opportunity_agent,
        required_env_vars=['QUERY_ENGINE_API_KEY', 'QUERY_ENGINE_MODEL_NAME']
    )


# ==================== Agent 注册表（便于扩展） ====================

AGENT_REGISTRY: Dict[str, Tuple[Callable, List[str]]] = {
    "fred": (run_fred_agent, ['QUERY_ENGINE_API_KEY', 'QUERY_ENGINE_MODEL_NAME', 'FRED_API_KEY']),
    "nty": (run_nty_agent, ['QUERY_ENGINE_API_KEY', 'QUERY_ENGINE_MODEL_NAME', 'TAVILY_API_KEY', 'NTY_NEWS_API_KEY']),
    "query": (run_query_agent, ['QUERY_ENGINE_API_KEY', 'QUERY_ENGINE_MODEL_NAME', 'TAVILY_API_KEY']),
    "opportunity": (run_opportunity_agent, ['QUERY_ENGINE_API_KEY', 'QUERY_ENGINE_MODEL_NAME']),
}


def main():
    parser = argparse.ArgumentParser(description="执行机会预测（使用 poly-mas Agent）")
    parser.add_argument("--source", type=str, required=True, 
                       choices=list(AGENT_REGISTRY.keys()),
                       help="数据源类型")
    parser.add_argument("--query", type=str, required=True,
                       help="预测查询")
    parser.add_argument("--run-id", type=int, required=True,
                       help="运行记录ID")
    parser.add_argument("--agent-run-id", type=int, required=True,
                       help="Agent运行记录ID")
    
    args = parser.parse_args()
    
    try:
        # 从注册表获取对应的运行函数
        if args.source not in AGENT_REGISTRY:
            raise ValueError(f"未知的数据源: {args.source}")
        
        run_func, _ = AGENT_REGISTRY[args.source]
        result = run_func(args.query, args.run_id, args.agent_run_id)
        
    except Exception as e:
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
