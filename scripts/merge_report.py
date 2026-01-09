#!/usr/bin/env python3
"""
合并报告脚本 - 调用 poly-mas 的 ReportEngine 生成综合报告

重构说明：
- 报告更新通过 stdout 输出，Node.js 服务监听解析（无需 HTTP API）
"""

import sys
import os
import argparse
import json
import traceback
from pathlib import Path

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

# ==================== 报告更新输出（通过 stdout，Node.js 监听） ====================

def emit_report_update(run_id: int, report: str):
    """
    通过 stdout 输出报告更新（Node.js 服务监听解析）
    
    格式: [REPORT_UPDATE]<JSON>
    这样 Node.js 可以通过监听 stdout 来更新报告，无需 HTTP API
    """
    report_data = {
        "type": "report_update",
        "runId": run_id,
        "report": report,
    }
    
    # 输出到 stdout，Node.js 会监听并解析
    print(f"[REPORT_UPDATE]{json.dumps(report_data, ensure_ascii=False)}", flush=True)

def generate_merged_report(query: str, reports: list, forum_logs: str = ""):
    """使用 ReportEngine 生成合并报告"""
    try:
        # 检查必需的配置
        required_env_vars = ['REPORT_ENGINE_API_KEY', 'REPORT_ENGINE_MODEL_NAME']
        missing_vars = [var for var in required_env_vars if not os.getenv(var)]
        if missing_vars:
            raise ValueError(f"缺少必需的环境变量: {', '.join(missing_vars)}。请确保 poly-mas/.env 文件已正确配置。")
        
        from ReportEngine.agent import ReportAgent
        from ReportEngine.utils.config import Settings
        
        print(f"[ReportEngine] 开始生成合并报告")
        print(f"[ReportEngine] 查询: {query}")
        print(f"[ReportEngine] 报告数量: {len(reports)}")
        
        # 创建配置
        config = Settings(
            REPORT_ENGINE_API_KEY=os.getenv('REPORT_ENGINE_API_KEY'),
            REPORT_ENGINE_BASE_URL=os.getenv('REPORT_ENGINE_BASE_URL'),
            REPORT_ENGINE_MODEL_NAME=os.getenv('REPORT_ENGINE_MODEL_NAME'),
            OUTPUT_DIR="final_reports",
        )
        
        # 创建 Agent 实例
        agent = ReportAgent(config)
        
        # 确保报告顺序正确：query, fred, nty, opportunity
        # 根据 source 字段排序
        report_map = {}
        for report in reports:
            source = report.get('source', '').lower()
            content = report.get('content', '')
            if source == 'query':
                report_map['query'] = content
            elif source == 'fred':
                report_map['fred'] = content
            elif source == 'nty':
                report_map['nty'] = content
            elif source == 'opportunity':
                report_map['opportunity'] = content
        
        # 按顺序添加：query, fred, nty, opportunity
        ordered_reports = [
            report_map.get('query', ''),
            report_map.get('fred', ''),
            report_map.get('nty', ''),
            report_map.get('opportunity', ''),
        ]
        
        # 如果无法判断，直接使用传入的顺序
        if not any(ordered_reports):
            ordered_reports = [r.get('content', '') for r in reports]
        
        print(f"[ReportEngine] 报告顺序: query({len(ordered_reports[0])}字符), fred({len(ordered_reports[1])}字符), nty({len(ordered_reports[2])}字符), opportunity({len(ordered_reports[3])}字符)")
        
        # 生成报告
        html_report = agent.generate_report(
            query=query,
            reports=ordered_reports,
            forum_logs=forum_logs,
            custom_template="",
            save_report=True
        )
        
        print(f"[ReportEngine] 合并报告生成完成，长度: {len(html_report)} 字符")
        return html_report
        
    except Exception as e:
        import traceback
        error_msg = f"ReportEngine 生成报告失败: {str(e)}\n{traceback.format_exc()}"
        print(f"[ReportEngine] {error_msg}", file=sys.stderr)
        raise

def main():
    parser = argparse.ArgumentParser(description="合并报告（使用 poly-mas ReportEngine）")
    parser.add_argument("--run-id", type=int, required=True,
                       help="运行记录ID")
    parser.add_argument("--query", type=str, required=True,
                       help="查询内容")
    parser.add_argument("--reports", type=str, required=True,
                       help="报告JSON数组（每个报告包含source和content字段）")
    parser.add_argument("--forum-logs", type=str, default="",
                       help="论坛日志内容（可选）")
    
    args = parser.parse_args()
    
    print(f"开始合并报告")
    print(f"运行ID: {args.run_id}")
    print(f"查询: {args.query}")
    
    try:
        # 解析报告JSON
        reports = json.loads(args.reports)
        
        # 生成合并报告
        merged_report = generate_merged_report(
            args.query,
            reports,
            args.forum_logs
        )
        
        # 通过 stdout 输出报告更新（Node.js 监听解析）
        emit_report_update(args.run_id, merged_report)
        
        
    except Exception as e:
        error_msg = f"合并报告失败: {str(e)}"
        print(f"[REPORT_UPDATE]{json.dumps({'type': 'report_update', 'runId': args.run_id, 'error': error_msg}, ensure_ascii=False)}", flush=True)
        print(f"合并报告失败: {e}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

