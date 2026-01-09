"use client"

import { useState, useEffect } from "react"
import ReactMarkdown from "react-markdown"
import type { OpportunityRunDetail, AgentRunLogItem } from "@/lib/api"
import { getOpportunityRunDetail, getAgentRunLogs } from "@/lib/api"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import {
  ArrowLeft,
  ExternalLink,
  CheckCircle2,
  Clock,
  AlertCircle,
  Database,
  FileText,
  TrendingUp,
  BarChart3,
} from "lucide-react"

interface RunDetailProps {
  runId: number
  onBack: () => void
}

const SOURCE_DISPLAY_NAMES: Record<string, string> = {
  fred: "Fred Engine",
  nty: "Nty Engine",
  query: "Query Engine",
}

const SOURCE_COLORS: Record<string, string> = {
  fred: "text-[#3b82f6] bg-[#3b82f6]/10",
  nty: "text-[#f59e0b] bg-[#f59e0b]/10",
  query: "text-[#8b5cf6] bg-[#8b5cf6]/10",
}

// 在组件内部添加预处理函数
const preprocessMarkdown = (content: string): string => {
  if (!content) return content;
  
  // 1. 处理 || 格式的表格，转换为标准 Markdown 表格
  // 匹配 ||col1||col2|| 格式，转换为 |col1|col2|
  let processed = content.replace(/\|\|([^|]+)\|\|/g, (match, cellContent) => {
    return `|${cellContent.trim()}|`;
  });
  
  // 2. 处理换行问题
  // 将单个换行符转换为双换行符（Markdown 段落分隔）
  // 但保留表格中的换行（表格行之间应该是单换行）
  const lines = processed.split('\n');
  const processedLines: string[] = [];
  let inTable = false;
  
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const isTableRow = /^\s*\|.*\|\s*$/.test(line) || /^\s*\|-+\|\s*$/.test(line);
    
    if (isTableRow) {
      inTable = true;
      processedLines.push(line);
    } else {
      if (inTable && line.trim() === '') {
        // 表格后的空行，结束表格
        inTable = false;
        processedLines.push('');
        processedLines.push('');
      } else if (inTable) {
        // 表格内的非表格行，结束表格
        inTable = false;
        processedLines.push('');
        processedLines.push('');
        processedLines.push(line);
      } else {
        // 普通行，如果前一行不是空行且不是表格，添加双换行
        if (line.trim() !== '' && processedLines.length > 0) {
          const prevLine = processedLines[processedLines.length - 1];
          if (prevLine.trim() !== '' && !/^\s*\|.*\|\s*$/.test(prevLine)) {
            processedLines.push('');
          }
        }
        processedLines.push(line);
      }
    }
  }
  
  return processedLines.join('\n');
};

// 处理 HTML 内容，添加深色主题样式
const processHtmlContent = (html: string): string => {
  if (!html) return html;
  
  // 检查是否已经包含 <style> 标签
  const hasStyleTag = /<style[\s>]/.test(html);
  
  // 深色主题样式
  const darkThemeStyle = `
    <style>
      body {
        background-color: #111827 !important;
        color: #f8fafc !important;
        margin: 0;
        padding: 16px;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', 'Cantarell', 'Fira Sans', 'Droid Sans', 'Helvetica Neue', sans-serif;
      }
      * {
        color: #f8fafc !important;
      }
      /* 保留一些元素的原始颜色（如链接） */
      a {
        color: #00a3e0 !important;
      }
      a:hover {
        color: #0066cc !important;
      }
      /* 表格样式 */
      table {
        border-collapse: collapse;
        width: 100%;
        margin: 16px 0;
      }
      th, td {
        border: 1px solid #1e293b;
        padding: 8px 12px;
        text-align: left;
      }
      th {
        background-color: #1a2332;
        font-weight: 600;
      }
      tr:nth-child(even) {
        background-color: #1a2332;
      }
      /* 代码块样式 */
      pre, code {
        background-color: #1a2332 !important;
        color: #94a3b8 !important;
        border: 1px solid #1e293b;
      }
      /* 其他元素 */
      h1, h2, h3, h4, h5, h6 {
        color: #f8fafc !important;
      }
      p {
        color: #94a3b8 !important;
      }
    </style>
  `;
  
  // 如果 HTML 没有 <head> 标签，添加一个
  if (!/<head[\s>]/.test(html)) {
    // 如果有 <html> 标签，在 <html> 后添加 <head>
    if (/<html[\s>]/.test(html)) {
      html = html.replace(/<html[^>]*>/, `$&<head>${darkThemeStyle}</head>`);
    } else if (/<body[\s>]/.test(html)) {
      // 如果有 <body> 标签，在 <body> 前添加 <head>
      html = html.replace(/<body[^>]*>/, `<head>${darkThemeStyle}</head>$&`);
    } else {
      // 如果没有结构标签，在开头添加
      html = `<head>${darkThemeStyle}</head>${html}`;
    }
  } else {
    // 如果有 <head> 标签，在 <head> 内添加样式
    if (!hasStyleTag) {
      html = html.replace(/<head[^>]*>/, `$&${darkThemeStyle}`);
    }
  }
  
  return html;
};

// 在组件外部或组件内部添加解析日志消息的函数
const parseLogMessage = (message: string): string => {
  if (!message) return message;
  
  // 匹配格式：日期时间 | 级别 | 模块信息 -   - 实际内容
  // 例如：2025-12-25 21:22:44.179 | INFO     | QueryEngine.agent:_initial_search_and_summary:313 -   - 找到 7 个搜索结果
  // 提取 " -   - " 之后的内容
  const match = message.match(/ -   - (.+)$/);
  if (match && match[1]) {
    return match[1].trim();
  }
  
  // 如果没有匹配到标准格式，尝试匹配其他可能的格式
  // 例如：日期时间 | 级别 | 模块信息 - 实际内容
  const match2 = message.match(/ \| [A-Z]+\s* \| .*? - (.+)$/);
  if (match2 && match2[1]) {
    return match2[1].trim();
  }
  
  // 如果都不匹配，返回原始消息
  return message;
};

export default function RunDetail({ runId, onBack }: RunDetailProps) {
  const [runDetail, setRunDetail] = useState<OpportunityRunDetail | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string>("")
  const [agentLogs, setAgentLogs] = useState<Record<number, AgentRunLogItem | null>>({})
  const [isLoadingLogs, setIsLoadingLogs] = useState(false)

  useEffect(() => {
    const loadRunDetail = async () => {
      setIsLoading(true)
      setError("")
      
      try {
        const detail = await getOpportunityRunDetail(runId)
        console.log("运行详情数据:", detail)
        console.log("Agent 运行数据:", detail.agentRuns)
        setRunDetail(detail)
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : "加载运行详情失败"
        setError(errorMessage)
        console.error("加载运行详情失败:", err)
      } finally {
        setIsLoading(false)
      }
    }

    loadRunDetail()
  }, [runId])

  // 如果正在运行，加载每个 agent 的最后一条日志
  useEffect(() => {
    const loadAgentLogs = async () => {
      if (!runDetail || runDetail.runStatus !== 'running') {
        return
      }

      setIsLoadingLogs(true)
      const logsMap: Record<number, AgentRunLogItem | null> = {}

      try {
        // 并行加载所有 agent 的最后一条需要显示的日志
        const logPromises = runDetail.agentRuns.map(async (agentRun) => {
          try {
            // 只获取标记为 shouldDisplay=true 的日志，按时间倒序
            const logs = await getAgentRunLogs(agentRun.id, {
              limit: 1, // 只需要最新的一条
              orderBy: 'desc', // 获取最新的日志
              shouldDisplay: 1, // 只获取需要显示的日志
            })
            // 过滤包含 "| INFO" 的日志，获取第一条匹配的
            console.log(logs)
            const matchingLog = logs.find(v => v.message.includes(`| INFO`))
            // 使用匹配的日志，如果没有匹配则使用最新的日志
            logsMap[agentRun.id] = matchingLog || logs[0] || null
          } catch (err) {
            console.error(`加载 Agent ${agentRun.id} 日志失败:`, err)
            logsMap[agentRun.id] = null
          }
        })

        await Promise.all(logPromises)
        setAgentLogs(logsMap)
      } catch (err) {
        console.error('加载 Agent 日志失败:', err)
      } finally {
        setIsLoadingLogs(false)
      }
    }

    loadAgentLogs()

    // 如果正在运行，每 3 秒刷新一次日志
    let intervalId: NodeJS.Timeout | null = null
    if (runDetail && runDetail.runStatus === 'running') {
      intervalId = setInterval(loadAgentLogs, 3000)
    }

    return () => {
      if (intervalId) {
        clearInterval(intervalId)
      }
    }
  }, [runDetail])

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle2 className="w-5 h-5 text-[#10b981]" />
      case "running":
        return <Clock className="w-5 h-5 text-[#f59e0b] animate-pulse" />
      case "failed":
        return <AlertCircle className="w-5 h-5 text-[#ef4444]" />
      default:
        return <Clock className="w-5 h-5 text-[#64748b]" />
    }
  }

  const getStatusLabel = (status: string) => {
    switch (status) {
      case "completed":
        return "已完成"
      case "running":
        return "运行中"
      case "failed":
        return "失败"
      default:
        return "未知"
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "completed":
        return "bg-[#10b981]/10 text-[#10b981] border-[#10b981]/20"
      case "running":
        return "bg-[#f59e0b]/10 text-[#f59e0b] border-[#f59e0b]/20"
      case "failed":
        return "bg-[#ef4444]/10 text-[#ef4444] border-[#ef4444]/20"
      default:
        return "bg-[#64748b]/10 text-[#64748b] border-[#64748b]/20"
    }
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Button onClick={onBack} variant="ghost" className="text-[#94a3b8] hover:text-[#f8fafc] hover:bg-[#1a2332]">
          <ArrowLeft className="w-4 h-4 mr-2" />
          返回
        </Button>
        <Card className="bg-[#111827] border-[#1e293b] p-12">
          <div className="text-center">
            <div className="w-8 h-8 border-2 border-[#0066cc] border-t-transparent rounded-full animate-spin mx-auto mb-4" />
            <p className="text-[#94a3b8]">加载运行详情中...</p>
          </div>
        </Card>
      </div>
    )
  }

  if (error) {
    return (
      <div className="space-y-6">
        <Button onClick={onBack} variant="ghost" className="text-[#94a3b8] hover:text-[#f8fafc] hover:bg-[#1a2332]">
          <ArrowLeft className="w-4 h-4 mr-2" />
          返回
        </Button>
        <Card className="bg-[#111827] border-[#ef4444] p-8">
          <div className="text-center">
            <p className="text-red-400 mb-2">加载失败</p>
            <p className="text-sm text-[#64748b]">{error}</p>
          </div>
        </Card>
      </div>
    )
  }

  if (!runDetail) {
    return null
  }

  return (
    <div className="space-y-6">
      {/* 返回按钮 */}
      <Button onClick={onBack} variant="ghost" className="text-[#94a3b8] hover:text-[#f8fafc] hover:bg-[#1a2332]">
        <ArrowLeft className="w-4 h-4 mr-2" />
        返回
      </Button>

      {/* 运行概览 - 只在非运行中状态时显示 */}
      {runDetail.runStatus !== 'running' && (
        <Card className="bg-[#111827] border-[#1e293b] p-6">
          <div className="flex items-start justify-between mb-6">
            <div>
              <h2 className="text-2xl font-bold text-[#f8fafc] mb-2">运行详情</h2>
              <div className="flex items-center gap-4 text-sm text-[#94a3b8]">
                <span>
                  运行 ID: <span className="text-[#00a3e0] font-mono">{runDetail.id}</span>
                </span>
                <span>•</span>
                <span>
                  运行时间: {new Date(runDetail.runTime).toLocaleString("zh-CN")}
                </span>
              </div>
            </div>
            <div className={`px-4 py-2 rounded-lg border ${getStatusColor(runDetail.runStatus)} flex items-center gap-2`}>
              {getStatusIcon(runDetail.runStatus)}
              <span className="font-medium">{getStatusLabel(runDetail.runStatus)}</span>
            </div>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-[#1a2332] rounded-lg p-4">
              <div className="text-sm text-[#64748b] mb-1">置信度</div>
              <div className="text-2xl font-bold text-[#00a3e0]">
                {runDetail.confidence ? `${(runDetail.confidence * 100).toFixed(0)}%` : "N/A"}
              </div>
            </div>
            <div className="bg-[#1a2332] rounded-lg p-4">
              <div className="text-sm text-[#64748b] mb-1">新闻数量</div>
              <div className="text-2xl font-bold text-[#f8fafc]">{runDetail.newsCount || 0}</div>
            </div>
            <div className="bg-[#1a2332] rounded-lg p-4">
              <div className="text-sm text-[#64748b] mb-1">数据源</div>
              <div className="text-2xl font-bold text-[#f8fafc]">
                {runDetail.dataSource ? runDetail.dataSource.split(",").length : 0}
              </div>
            </div>
            <div className="bg-[#1a2332] rounded-lg p-4">
              <div className="text-sm text-[#64748b] mb-1">Agent 数量</div>
              <div className="text-2xl font-bold text-[#f8fafc]">{runDetail.agentRuns.length}</div>
            </div>
          </div>
        </Card>
      )}

      {/* Agent 运行详情 */}
      <Card className="bg-[#111827] border-[#1e293b] p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-xl font-bold text-[#f8fafc] flex items-center gap-2">
            <Database className="w-6 h-6" />
            数据源 Agent 输出
          </h3>
          {runDetail.agentRuns && runDetail.agentRuns.length > 0 && (
            <span className="text-sm text-[#64748b]">
              共 {runDetail.agentRuns.length} 个 Agent
            </span>
          )}
        </div>
        
        {runDetail.agentRuns && runDetail.agentRuns.length > 0 ? (
          <div className="space-y-4">
            {runDetail.agentRuns.map((agentRun, index) => {
              const displayName = SOURCE_DISPLAY_NAMES[agentRun.source] || agentRun.source
              const colorClass = SOURCE_COLORS[agentRun.source] || "text-[#64748b] bg-[#64748b]/10"
              
              return (
                <div key={agentRun.id || index} className="bg-[#1a2332] rounded-lg p-6 border border-[#1e293b] hover:border-[#0066cc]/50 transition-colors">
                  {/* Agent 头部信息 */}
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-3 flex-wrap">
                      <div className={`px-3 py-1 rounded-lg font-semibold ${colorClass}`}>
                        {displayName}
                      </div>
                      <div className={`px-3 py-1 rounded-lg border text-sm ${getStatusColor(agentRun.runStatus)} flex items-center gap-2`}>
                        {getStatusIcon(agentRun.runStatus)}
                        <span>{getStatusLabel(agentRun.runStatus)}</span>
                      </div>
                      {agentRun.source && (
                        <div className="text-xs text-[#64748b] bg-[#111827] px-2 py-1 rounded">
                          数据源: {agentRun.source}
                        </div>
                      )}
                    </div>
                    {agentRun.streamlitUrl && (
                      <a
                        href={agentRun.streamlitUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-2 text-sm text-[#00a3e0] hover:text-[#0066cc] transition-colors px-3 py-1 rounded-lg hover:bg-[#0066cc]/10"
                      >
                        <ExternalLink className="w-4 h-4" />
                        查看可视化
                      </a>
                    )}
                  </div>

                  {/* Agent 统计信息 - 运行中时也显示新闻数量（如果有值） */}
                  {runDetail.runStatus !== 'running' ? (
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-4">
                      <div className="bg-[#111827] rounded-lg p-3 border border-[#1e293b]">
                        <div className="text-xs text-[#64748b] mb-1">新闻数量</div>
                        <div className="text-lg font-bold text-[#f8fafc]">{agentRun.newsCount ?? 0}</div>
                      </div>
                      <div className="bg-[#111827] rounded-lg p-3 border border-[#1e293b]">
                        <div className="text-xs text-[#64748b] mb-1">数据源标识</div>
                        <div className="text-lg font-bold text-[#f8fafc] truncate" title={agentRun.dataSource || ""}>
                          {agentRun.dataSource || "N/A"}
                        </div>
                      </div>
                      <div className="bg-[#111827] rounded-lg p-3 border border-[#1e293b]">
                        <div className="text-xs text-[#64748b] mb-1">Agent 运行 ID</div>
                        <div className="text-lg font-bold text-[#00a3e0] font-mono">{agentRun.id}</div>
                      </div>
                    </div>
                  ) : (
                    // 运行中时，只显示新闻数量（如果有值）
                    agentRun.newsCount !== null && agentRun.newsCount !== undefined && (
                      <div className="mb-4">
                        <div className="bg-[#111827] rounded-lg p-3 border border-[#1e293b] inline-block">
                          <div className="text-xs text-[#64748b] mb-1">新闻数量</div>
                          <div className="text-lg font-bold text-[#f8fafc]">{agentRun.newsCount}</div>
                        </div>
                      </div>
                    )
                  )}

                  {/* Agent 输出报告 - 根据运行状态显示不同内容 */}
                  {runDetail.runStatus === 'running' ? (
                    // 正在运行时，显示最后一条日志
                    <div className="bg-[#111827] rounded-lg p-4 border border-[#1e293b]">
                      <div className="flex items-center gap-2 mb-3">
                        <Clock className="w-4 h-4 text-[#f59e0b] animate-pulse" />
                        <span className="text-sm font-semibold text-[#64748b] uppercase tracking-wider">
                          {displayName} 运行日志
                        </span>
                        {isLoadingLogs && (
                          <div className="w-3 h-3 border border-[#0066cc] border-t-transparent rounded-full animate-spin" />
                        )}
                      </div>
                      {agentLogs[agentRun.id] ? (
                        <div className="space-y-2">
                          <div className="flex items-center gap-2 text-xs text-[#64748b]">
                            <span className={`px-2 py-0.5 rounded ${
                              agentLogs[agentRun.id]!.logLevel === 'error' 
                                ? 'bg-[#ef4444]/10 text-[#ef4444]' 
                                : agentLogs[agentRun.id]!.logLevel === 'warning'
                                ? 'bg-[#f59e0b]/10 text-[#f59e0b]'
                                : 'bg-[#64748b]/10 text-[#64748b]'
                            }`}>
                              {agentLogs[agentRun.id]!.logLevel.toUpperCase()}
                            </span>
                            <span>
                              {new Date(agentLogs[agentRun.id]!.timestamp).toLocaleString("zh-CN")}
                            </span>
                          </div>
                          <div className="text-sm text-[#94a3b8] leading-relaxed whitespace-pre-wrap break-words bg-[#1a2332] p-3 rounded border border-[#1e293b]">
                            {parseLogMessage(agentLogs[agentRun.id]!.message)}
                          </div>
                        </div>
                      ) : isLoadingLogs ? (
                        <div className="text-sm text-[#64748b] italic py-2">
                          加载日志中...
                        </div>
                      ) : (
                        <div className="text-sm text-[#64748b] italic py-2">
                          暂无运行日志
                        </div>
                      )}
                    </div>
                  ) : (
                    // 运行完成时，显示报告
                    <div className="bg-[#111827] rounded-lg p-4 border border-[#1e293b]">
                      <div className="flex items-center gap-2 mb-3">
                        <FileText className="w-4 h-4 text-[#64748b]" />
                        <span className="text-sm font-semibold text-[#64748b] uppercase tracking-wider">
                          {displayName} 输出报告
                        </span>
                      </div>
                      {agentRun.report ? (
                        <div className="h-[400px] overflow-y-auto pr-2">
                          <div className="prose prose-invert max-w-none prose-sm text-[#94a3b8] leading-relaxed">
                            <ReactMarkdown
                              components={{
                                // 自定义样式
                                h1: ({ children }) => <h1 className="text-[#f8fafc] text-xl font-bold mb-4 mt-6">{children}</h1>,
                                h2: ({ children }) => <h2 className="text-[#f8fafc] text-lg font-bold mb-3 mt-5">{children}</h2>,
                                h3: ({ children }) => <h3 className="text-[#f8fafc] text-base font-bold mb-2 mt-4">{children}</h3>,
                                p: ({ children }) => <p className="text-[#94a3b8] mb-3 leading-relaxed">{children}</p>,
                                ul: ({ children }) => <ul className="list-disc list-inside mb-3 text-[#94a3b8] space-y-1">{children}</ul>,
                                ol: ({ children }) => <ol className="list-decimal list-inside mb-3 text-[#94a3b8] space-y-1">{children}</ol>,
                                li: ({ children }) => <li className="text-[#94a3b8]">{children}</li>,
                                table: ({ children }) => (
                                  <div className="overflow-x-auto mb-3">
                                    <table className="min-w-full border-collapse border border-[#1e293b]">
                                      {children}
                                    </table>
                                  </div>
                                ),
                                thead: ({ children }) => <thead className="bg-[#1a2332]">{children}</thead>,
                                tbody: ({ children }) => <tbody>{children}</tbody>,
                                tr: ({ children }) => <tr className="border-b border-[#1e293b]">{children}</tr>,
                                th: ({ children }) => (
                                  <th className="border border-[#1e293b] px-4 py-2 text-left text-[#f8fafc] font-semibold">
                                    {children}
                                  </th>
                                ),
                                td: ({ children }) => (
                                  <td className="border border-[#1e293b] px-4 py-2 text-[#94a3b8]">
                                    {children}
                                  </td>
                                ),
                                code: ({ children, className }) => {
                                  const isInline = !className;
                                  return isInline ? (
                                    <code className="bg-[#1a2332] text-[#00a3e0] px-1.5 py-0.5 rounded text-sm font-mono">{children}</code>
                                  ) : (
                                    <code className="block bg-[#1a2332] text-[#94a3b8] p-3 rounded border border-[#1e293b] overflow-x-auto text-sm font-mono mb-3">{children}</code>
                                  );
                                },
                                pre: ({ children }) => <pre className="mb-3">{children}</pre>,
                                blockquote: ({ children }) => <blockquote className="border-l-4 border-[#00a3e0] pl-4 italic text-[#94a3b8] mb-3">{children}</blockquote>,
                                a: ({ children, href }) => <a href={href} target="_blank" rel="noopener noreferrer" className="text-[#00a3e0] hover:text-[#0066cc] underline">{children}</a>,
                                strong: ({ children }) => <strong className="text-[#f8fafc] font-semibold">{children}</strong>,
                                em: ({ children }) => <em className="text-[#94a3b8] italic">{children}</em>,
                              }}
                            >
                              {preprocessMarkdown(agentRun.report)}
                            </ReactMarkdown>
                          </div>
                        </div>
                      ) : (
                        <div className="text-sm text-[#64748b] italic py-2">
                          该 Agent 暂无报告内容
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        ) : (
          <div className="text-center py-12 text-[#64748b]">
            <Database className="w-12 h-12 mx-auto mb-4 opacity-50" />
            <p className="mb-2">暂无 Agent 运行数据</p>
            <p className="text-xs">
              {runDetail.agentRuns ? "agentRuns 数组为空" : "agentRuns 数据不存在"}
            </p>
          </div>
        )}
      </Card>

      {/* 最终运行结果 */}
      {runDetail.report && (
        <Card className="bg-[#111827] border-[#1e293b] p-6">
          <h3 className="text-xl font-bold text-[#f8fafc] mb-6 flex items-center gap-2">
            <BarChart3 className="w-6 h-6" />
            最终运行结果
          </h3>
          <div className="bg-[#1a2332] rounded-lg p-6 border border-[#1e293b]">
            <div className="h-[600px] overflow-hidden rounded-lg border border-[#1e293b]">
              <iframe
                srcDoc={processHtmlContent(runDetail.report)}
                className="w-full h-full border-0"
                sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-modals"
                title="最终运行结果"
              />
            </div>
          </div>
        </Card>
      )}
    </div>
  )
}

