"use client"

import type { StrategyItem, PredictionOption } from "@/types/dashboard"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import {
  ArrowLeft,
  ExternalLink,
  CheckCircle2,
  Clock,
  AlertCircle,
  Activity,
  Database,
  Search,
  Brain,
  ArrowDown,
} from "lucide-react"

interface StrategyDetailProps {
  strategy: StrategyItem
  selectedOption: "yes" | "no"
  onBack: () => void
  onDataSourceClick: (name: string, type: string) => void
}

export default function StrategyDetail({ strategy, selectedOption, onBack, onDataSourceClick }: StrategyDetailProps) {
  const prediction: PredictionOption = strategy.predictions[selectedOption]

  const getActionColor = (action: string) => {
    switch (action) {
      case "BUY":
        return "text-[#10b981] bg-[#10b981]/10"
      case "SELL":
        return "text-[#ef4444] bg-[#ef4444]/10"
      case "HOLD":
        return "text-[#f59e0b] bg-[#f59e0b]/10"
      default:
        return "text-[#64748b] bg-[#64748b]/10"
    }
  }

  const getRiskColor = (risk: string) => {
    switch (risk) {
      case "low":
        return "text-[#10b981]"
      case "medium":
        return "text-[#f59e0b]"
      case "high":
        return "text-[#ef4444]"
      default:
        return "text-[#64748b]"
    }
  }

  const getStepIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle2 className="w-5 h-5 text-[#10b981]" />
      case "running":
        return <Clock className="w-5 h-5 text-[#f59e0b] animate-pulse" />
      case "error":
        return <AlertCircle className="w-5 h-5 text-[#ef4444]" />
      default:
        return <Clock className="w-5 h-5 text-[#64748b]" />
    }
  }

  const getAgentIcon = (agentName: string) => {
    if (agentName.includes("数据")) return <Database className="w-5 h-5" />
    if (agentName.includes("研究")) return <Search className="w-5 h-5" />
    if (agentName.includes("决策") || agentName.includes("策略")) return <Brain className="w-5 h-5" />
    return <Activity className="w-5 h-5" />
  }

  return (
    <div className="space-y-6">
      {/* 返回按钮 */}
      <Button onClick={onBack} variant="ghost" className="text-[#94a3b8] hover:text-[#f8fafc] hover:bg-[#1a2332]">
        <ArrowLeft className="w-4 h-4 mr-2" />
        {"返回机会详情"}
      </Button>

      <Card className="bg-[#111827] border-[#1e293b] p-6">
        <div className="flex items-start justify-between mb-6">
          <div className="flex items-center gap-4">
            <div
              className={`px-4 py-2 rounded-full text-lg font-bold ${
                selectedOption === "yes" ? "bg-[#10b981] text-white" : "bg-[#ef4444] text-white"
              }`}
            >
              {selectedOption === "yes" ? "预测：是" : "预测：否"}
            </div>
            <span className={`px-4 py-2 rounded-full text-lg font-bold ${getActionColor(prediction.action)}`}>
              {prediction.action}
            </span>
            <div>
              <div className="text-sm text-[#64748b] mb-1">{"策略生成时间"}</div>
              <div className="text-[#f8fafc]">{new Date(strategy.timestamp).toLocaleString("zh-CN")}</div>
            </div>
          </div>
          <div className="text-right">
            <div className="text-sm text-[#64748b] mb-1">{"策略 ID"}</div>
            <div className="text-[#00a3e0] font-mono">{strategy.id}</div>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">{"置信度"}</div>
            <div className="text-2xl font-bold text-[#00a3e0]">{(prediction.confidence * 100).toFixed(0)}%</div>
          </div>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">{"风险等级"}</div>
            <div className={`text-2xl font-bold ${getRiskColor(prediction.riskLevel)}`}>
              {prediction.riskLevel.toUpperCase()}
            </div>
          </div>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">{"预期收益"}</div>
            <div className="text-2xl font-bold text-[#10b981]">{prediction.expectedReturn}</div>
          </div>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">{"时间范围"}</div>
            <div className="text-2xl font-bold text-[#f8fafc]">{prediction.timeframe}</div>
          </div>
        </div>
      </Card>

      {/* 执行流程模块 */}
      {strategy.agentExecutionFlow && strategy.agentExecutionFlow.length > 0 && (
        <Card className="bg-[#111827] border-[#1e293b] p-6">
          <h3 className="text-xl font-bold text-[#f8fafc] mb-6">{"执行流程"}</h3>
          <div className="flex flex-col items-center gap-6">
            {strategy.agentExecutionFlow.map((agent, index) => (
              <div key={agent.id} className="w-full">
                {/* Agent流程节点 */}
                <div className="bg-[#1a2332] rounded-xl p-6 border-2 border-[#1e293b] hover:border-[#00a3e0] transition-all shadow-lg">
                  <div className="flex items-start gap-4">
                    {/* Agent图标和状态指示器 */}
                    <div className="flex flex-col items-center gap-3">
                      <div
                        className={`p-4 rounded-xl shadow-lg ${
                          agent.status === "completed"
                            ? "bg-[#10b981]/20 text-[#10b981] ring-2 ring-[#10b981]/50"
                            : agent.status === "running"
                              ? "bg-[#f59e0b]/20 text-[#f59e0b] ring-2 ring-[#f59e0b]/50 animate-pulse"
                              : agent.status === "error"
                                ? "bg-[#ef4444]/20 text-[#ef4444] ring-2 ring-[#ef4444]/50"
                                : "bg-[#64748b]/20 text-[#64748b] ring-2 ring-[#64748b]/50"
                        }`}
                      >
                        {getAgentIcon(agent.agentName)}
                      </div>
                      {getStepIcon(agent.status)}
                    </div>

                    <div className="flex-1">
                      {/* Agent名称和描述 */}
                      <div className="mb-4">
                        <h4 className="text-[#f8fafc] font-bold text-xl mb-2">{agent.agentName}</h4>
                        <p className="text-sm text-[#94a3b8]">{agent.description}</p>
                      </div>

                      {/* 时间和进度信息 */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                        <div className="bg-[#111827] rounded-lg p-3">
                          <div className="text-xs text-[#64748b] mb-1">{"开始时间"}</div>
                          <div className="text-sm text-[#f8fafc] font-mono">
                            {new Date(agent.startTime).toLocaleString("zh-CN")}
                          </div>
                        </div>
                        {agent.endTime && (
                          <div className="bg-[#111827] rounded-lg p-3">
                            <div className="text-xs text-[#64748b] mb-1">{"耗时"}</div>
                            <div className="text-sm text-[#00a3e0] font-bold">
                              {Math.round(
                                (new Date(agent.endTime).getTime() - new Date(agent.startTime).getTime()) / 1000,
                              ) + "s"}
                            </div>
                          </div>
                        )}
                      </div>

                      {/* 执行进度条 */}
                      <div className="mb-4">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm text-[#64748b]">{"执行进度"}</span>
                          <span className="text-sm text-[#00a3e0] font-bold">{agent.progress}%</span>
                        </div>
                        <div className="w-full bg-[#111827] rounded-full h-3 overflow-hidden">
                          <div
                            className={`h-3 rounded-full transition-all duration-500 ${
                              agent.status === "completed"
                                ? "bg-gradient-to-r from-[#10b981] to-[#059669]"
                                : agent.status === "running"
                                  ? "bg-gradient-to-r from-[#f59e0b] to-[#d97706] animate-pulse"
                                  : agent.status === "error"
                                    ? "bg-gradient-to-r from-[#ef4444] to-[#dc2626]"
                                    : "bg-gradient-to-r from-[#64748b] to-[#475569]"
                            }`}
                            style={{ width: `${agent.progress}%` }}
                          />
                        </div>
                      </div>

                      {/* 执行结果 */}
                      {agent.output && (
                        <div className="bg-[#111827] rounded-lg p-4 mb-4 border border-[#1e293b]">
                          <div className="text-xs text-[#64748b] mb-2 font-semibold uppercase tracking-wider">
                            {"执行结果"}
                          </div>
                          <p className="text-sm text-[#94a3b8] leading-relaxed">{agent.output}</p>
                        </div>
                      )}

                      {/* 关键数据指标 */}
                      {agent.metrics && (
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
                          {Object.entries(agent.metrics).map(([key, value]) => (
                            <div key={key} className="bg-[#111827] rounded-lg p-3 border border-[#1e293b]">
                              <div className="text-xs text-[#64748b] mb-1">{key}</div>
                              <div className="text-lg font-bold text-[#00a3e0]">
                                {typeof value === "number"
                                  ? value < 1
                                    ? `${(value * 100).toFixed(0)}%`
                                    : value.toLocaleString()
                                  : value}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}

                      {/* 数据源点击功能 */}
                      {agent.dataSources && agent.dataSources.length > 0 && (
                        <div className="pt-4 border-t border-[#1e293b]">
                          <div className="text-xs text-[#64748b] mb-3 font-semibold uppercase tracking-wider">
                            {"数据源 (" + agent.dataSources.length + ")"}
                          </div>
                          <div className="space-y-2">
                            {agent.dataSources.map((source) => (
                              <button
                                key={source.id}
                                onClick={() => onDataSourceClick(source.name, source.type)}
                                className="w-full flex items-center gap-3 text-sm text-[#00a3e0] hover:text-[#0066cc] transition-colors group bg-[#111827] rounded-lg p-3 border border-[#1e293b] hover:border-[#00a3e0]"
                              >
                                <ExternalLink className="w-4 h-4 flex-shrink-0" />
                                <span className="flex-1 text-left truncate group-hover:underline font-medium">
                                  {source.name}
                                </span>
                                <span className="text-xs text-[#64748b] bg-[#1a2332] px-2 py-1 rounded">
                                  {source.type}
                                </span>
                              </button>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                {/* 流程箭头 */}
                {index < strategy.agentExecutionFlow!.length - 1 && (
                  <div className="flex flex-col items-center py-4">
                    <ArrowDown className="w-8 h-8 text-[#00a3e0] animate-bounce" />
                    <div className="w-[2px] h-4 bg-gradient-to-b from-[#00a3e0] to-transparent" />
                  </div>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* 策略推导说明 */}
      {prediction.result && (
        <Card className="bg-[#111827] border-[#1e293b] p-6">
          <h3 className="text-xl font-bold text-[#f8fafc] mb-4">{"策略推导说明"}</h3>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-3">{"AI推导说明"}</div>
            <p className="text-[#94a3b8] leading-relaxed whitespace-pre-line">{prediction.result}</p>
          </div>
        </Card>
      )}

      {/* 事件摘要列表 */}
      {prediction.eventSummaries && prediction.eventSummaries.length > 0 && (
        <Card className="bg-[#111827] border-[#1e293b] p-6">
          <h3 className="text-xl font-bold text-[#f8fafc] mb-4">{"事件摘要列表"}</h3>
          <div className="space-y-4">
            {prediction.eventSummaries.map((event) => (
              <div key={event.id} className="bg-[#1a2332] rounded-lg p-4">
                <div className="flex items-start justify-between mb-3">
                  <h4 className="text-[#f8fafc] font-semibold flex-1">{event.title}</h4>
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-[#00a3e0] font-semibold">{(event.relevance * 100).toFixed(0)}%</span>
                    <span className="text-xs text-[#64748b]">
                      {new Date(event.timestamp).toLocaleDateString("zh-CN")}
                    </span>
                  </div>
                </div>
                <p className="text-sm text-[#94a3b8] leading-relaxed mb-3">{event.summary}</p>
                {event.sourceUrls && event.sourceUrls.length > 0 && (
                  <div className="pt-3 border-t border-[#1e293b]">
                    <div className="text-xs text-[#64748b] mb-2">{"相关源链接"}</div>
                    <div className="space-y-2">
                      {event.sourceUrls.map((source, idx) => (
                        <a
                          key={idx}
                          href={source.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center gap-2 text-sm text-[#00a3e0] hover:text-[#0066cc] transition-colors group"
                        >
                          <ExternalLink className="w-3 h-3 flex-shrink-0" />
                          <span className="flex-1 truncate group-hover:underline">{source.title}</span>
                          <span className="text-xs text-[#64748b]">{source.source}</span>
                        </a>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* 策略定制规则 */}
      {prediction.customRules && (
        <Card className="bg-[#111827] border-[#1e293b] p-6">
          <h3 className="text-xl font-bold text-[#f8fafc] mb-4">{"策略定制规则"}</h3>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <p className="text-[#94a3b8] leading-relaxed whitespace-pre-line">{prediction.customRules}</p>
          </div>
        </Card>
      )}
    </div>
  )
}
