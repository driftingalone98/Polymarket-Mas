"use client"

import { useState, useEffect } from "react"
import type { Topic, StrategyItem } from "@/types/dashboard"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { TrendingUp, TrendingDown, Minus, Check, X, Clock, Play } from "lucide-react"
import { getOpportunityRuns, startPrediction, ApiError } from "@/lib/api"
import { mapRunsToStrategies } from "@/lib/run-mapper"
import { useToast } from "@/hooks/use-toast"

interface TopicDetailProps {
  topic: Topic
  onStrategyClick: (strategy: StrategyItem, selectedOption: "yes" | "no") => void
  onRunDetailClick?: (runId: number) => void
  onPredictionStarted?: () => void // 预测启动后的回调，用于刷新数据
}

export default function TopicDetail({ topic, onStrategyClick, onRunDetailClick, onPredictionStarted }: TopicDetailProps) {
  const [strategies, setStrategies] = useState<StrategyItem[]>([])
  const [isLoadingStrategies, setIsLoadingStrategies] = useState(false)
  const [strategiesError, setStrategiesError] = useState<string>("")
  const [isStartingPrediction, setIsStartingPrediction] = useState(false)
  const { toast } = useToast()

  // 加载运行列表（策略决策）的函数
  const loadRuns = async () => {
    setIsLoadingStrategies(true)
    setStrategiesError("")
    
    try {
      const opportunityId = parseInt(topic.id)
      if (isNaN(opportunityId)) {
        setStrategiesError("无效的机会ID")
        return
      }
      
      const runs = await getOpportunityRuns(opportunityId)
      const mappedStrategies = mapRunsToStrategies(runs)
      setStrategies(mappedStrategies)
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : "加载运行列表失败"
      setStrategiesError(errorMessage)
      console.error("加载运行列表失败:", error)
    } finally {
      setIsLoadingStrategies(false)
    }
  }

  // 加载运行列表（策略决策）
  useEffect(() => {
    loadRuns()
  }, [topic.id])

  const sortedStrategies = [...strategies].sort(
    (a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime(),
  )

  const [selectedOptions, setSelectedOptions] = useState<Record<string, "yes" | "no">>(
    Object.fromEntries(strategies.map((s) => [s.id, "yes"])),
  )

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

  const getStatusIcon = (status: string | undefined) => {
    switch (status) {
      case "completed":
        return <Check className="w-4 h-4 text-[#10b981]" />
      case "running":
        return <Clock className="w-4 h-4 text-[#f59e0b] animate-pulse" />
      case "failed":
        return <X className="w-4 h-4 text-[#ef4444]" />
      default:
        return <Clock className="w-4 h-4 text-[#64748b]" />
    }
  }

  const getStatusLabel = (status: string | undefined) => {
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

  const getStatusColor = (status: string | undefined) => {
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

  // 启动预测
  const handleStartPrediction = async () => {
    const opportunityId = parseInt(topic.id)
    if (isNaN(opportunityId)) {
      toast({
        title: "错误",
        description: "无效的机会ID",
        variant: "destructive",
      })
      return
    }

    setIsStartingPrediction(true)
    try {
      const result = await startPrediction(opportunityId)
      toast({
        title: "成功",
        description: result.message || "预测任务已启动",
      })
      
      // 刷新策略决策列表（延迟一下，确保后端数据已更新）
      setTimeout(() => {
        loadRuns()
      }, 1000)
      
      // 调用回调刷新数据（用于刷新机会列表）
      if (onPredictionStarted) {
        onPredictionStarted()
      }
    } catch (error) {
      let errorTitle = "启动失败"
      let errorMessage = "启动预测失败"
      
      // 处理 API 错误（包含状态码）
      if (error instanceof ApiError) {
        // 409 冲突：正在执行其他任务
        console.log(error.data)
        console.log(error.status)
        console.log(error.message)
        if (error.status === 409) {
          errorTitle = "无法启动"
          errorMessage = "当前有正在执行的预测任务，请等待完成后再启动新的预测"
          
          // 如果有运行中的任务信息，显示更详细的提示
          
        } else if (error.status === 404) {
          errorTitle = "未找到"
          errorMessage = error.message || "机会不存在"
        } else if (error.status === 400) {
          errorTitle = "请求错误"
          errorMessage = error.message || "无效的请求参数"
        } else {
          errorMessage = error.message || `启动预测失败 (状态码: ${error.status})`
        }
      } else if (error instanceof Error) {
        errorMessage = error.message
      } else {
        errorMessage = String(error)
      }
      toast({
        title: errorTitle,
        description: errorMessage,
        variant: "destructive",
      })
    } finally {
      setIsStartingPrediction(false)
    }
  }

  const isRunning = topic.status === "running"
  const canStart = !isRunning && !isStartingPrediction

  return (
    <div className="space-y-6">
      {/* 机会概览 */}
      <Card className="bg-[#111827] border-[#1e293b] p-6">
        <div className="flex items-start justify-between mb-4">
          <div className="flex-1">
            <h2 className="text-2xl font-bold text-[#f8fafc] mb-2 text-balance">{topic.title}</h2>
            <div className="flex items-center gap-4 text-sm text-[#94a3b8]">
              <span>
                {"机会 ID:"} <span className="text-[#00a3e0] font-mono">{topic.id}</span>
              </span>
              <span>{"•"}</span>
              <span>
                {"最后更新:"} {new Date(topic.lastUpdate).toLocaleString("zh-CN")}
              </span>
            </div>
          </div>
          <div className="flex-shrink-0 ml-4">
            <Button
              onClick={handleStartPrediction}
              disabled={!canStart}
              className={`${
                canStart
                  ? "bg-[#0066cc] hover:bg-[#0052a3] text-white"
                  : "bg-[#1e293b] text-[#64748b] cursor-not-allowed"
              } transition-colors`}
            >
              {isStartingPrediction ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-2" />
                  启动中...
                </>
              ) : isRunning ? (
                <>
                  <Clock className="w-4 h-4 mr-2" />
                  运行中
                </>
              ) : (
                <>
                  <Play className="w-4 h-4 mr-2" />
                  开始运行
                </>
              )}
            </Button>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">{"当前预测"}</div>
            <div className="text-xl font-bold text-[#f8fafc]">{topic.prediction}</div>
          </div>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">{"置信度"}</div>
            <div className="text-xl font-bold text-[#00a3e0]">{(topic.confidence * 100).toFixed(0)}%</div>
          </div>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">{"新闻数量"}</div>
            <div className="text-xl font-bold text-[#f8fafc]">{topic.newsCount}</div>
          </div>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">{"数据源"}</div>
            <div className="text-xl font-bold text-[#f8fafc]">{topic.sourcesCount}</div>
          </div>
        </div>
      </Card>

      <Card className="bg-[#111827] border-[#1e293b] p-6">
        <h3 className="text-xl font-bold text-[#f8fafc] mb-6">{"策略决策"}</h3>

        {isLoadingStrategies ? (
          <div className="text-center py-12">
            <div className="w-8 h-8 border-2 border-[#0066cc] border-t-transparent rounded-full animate-spin mx-auto mb-4" />
            <p className="text-[#64748b]">加载运行列表中...</p>
          </div>
        ) : strategiesError ? (
          <div className="text-center py-12">
            <p className="text-red-400 mb-2">加载失败</p>
            <p className="text-sm text-[#64748b]">{strategiesError}</p>
          </div>
        ) : sortedStrategies.length === 0 ? (
          <div className="text-center py-12 text-[#64748b]">{"暂无策略记录"}</div>
        ) : (
          <div className="space-y-4">
            {sortedStrategies.map((strategy, index) => {
              const isRunning = strategy.runStatus === 'running'
              const selectedOption = strategy.selectedOption || '--'
              const confidence = strategy.confidence
              const riskLevel = strategy.riskLevel
              const expectedReturn = strategy.expectedReturn || '--'
              const timestamp = new Date(strategy.timestamp).toLocaleString("zh-CN")

              return (
                <div key={strategy.id} className="relative">
                  {/* 时间线连接线 */}
                  {index < sortedStrategies.length - 1 && (
                    <div className="absolute left-[19px] top-[48px] w-[2px] h-[calc(100%+16px)] bg-[#1e293b]" />
                  )}

                  <div className="flex gap-4">
                    {/* 时间线节点 */}
                    <div className="flex flex-col items-center flex-shrink-0">
                      <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                        isRunning ? 'bg-[#f59e0b] animate-pulse' : 'bg-[#0066cc]'
                      }`}>
                        {isRunning ? (
                          <Clock className="w-5 h-5 text-white" />
                        ) : (
                          <TrendingUp className="w-5 h-5 text-white" />
                        )}
                      </div>
                    </div>

                    {/* 策略卡片 */}
                    <div className="flex-1">
                      <Card className="bg-[#1a2332] border-[#1e293b] hover:border-[#0066cc]/50 transition-colors">
                        <div className="p-4">
                          <div className="flex items-center justify-between mb-4">
                            <div className="flex items-center gap-3">
                              <span className="text-sm text-[#64748b]">{"选择的选项："}</span>
                              <span className={`px-3 py-1 rounded-lg text-sm font-medium ${
                                selectedOption === '是' || selectedOption === 'yes'
                                  ? 'bg-[#10b981]/10 text-[#10b981]'
                                  : selectedOption === '否' || selectedOption === 'no'
                                  ? 'bg-[#ef4444]/10 text-[#ef4444]'
                                  : 'bg-[#64748b]/10 text-[#64748b]'
                              }`}>
                                {selectedOption}
                              </span>
                              <div className={`px-3 py-1 rounded-lg border text-sm flex items-center gap-2 ${getStatusColor(strategy.runStatus)}`}>
                                {getStatusIcon(strategy.runStatus)}
                                <span className="font-medium">{getStatusLabel(strategy.runStatus)}</span>
                              </div>
                            </div>
                            <div className="flex items-center gap-2">
                              <span className="text-sm text-[#64748b]">{timestamp}</span>
                              {onRunDetailClick && strategy.id.startsWith('run-') && (
                                <button
                                  onClick={() => {
                                    const runId = parseInt(strategy.id.replace('run-', ''))
                                    if (!isNaN(runId)) {
                                      onRunDetailClick(runId)
                                    }
                                  }}
                                  className="px-3 py-2 text-sm text-[#00a3e0] hover:text-[#0066cc] hover:bg-[#1a2332] rounded-lg transition-colors"
                                >
                                  查看详情
                                </button>
                              )}
                            </div>
                          </div>

                          <div className="grid grid-cols-4 gap-4">
                            <div>
                              <div className="text-xs text-[#64748b] mb-1">{"置信度"}</div>
                              <div className="text-lg font-bold text-[#00a3e0]">
                                {isRunning ? '--' : (confidence !== null && confidence !== undefined) ? `${(confidence * 100).toFixed(0)}%` : '--'}
                              </div>
                            </div>
                            <div>
                              <div className="text-xs text-[#64748b] mb-1">{"风险等级"}</div>
                              <div className={`text-lg font-bold ${
                                isRunning 
                                  ? 'text-[#64748b]' 
                                  : riskLevel 
                                    ? getRiskColor(riskLevel) 
                                    : 'text-[#64748b]'
                              }`}>
                                {isRunning ? '--' : riskLevel ? riskLevel.toUpperCase() : '--'}
                              </div>
                            </div>
                            <div>
                              <div className="text-xs text-[#64748b] mb-1">{"预测收益"}</div>
                              <div className="text-lg font-bold text-[#10b981]">
                                {isRunning ? '--' : expectedReturn}
                              </div>
                            </div>
                            <div>
                              <div className="text-xs text-[#64748b] mb-1">{"预测时间"}</div>
                              <div className="text-sm font-medium text-[#94a3b8]">
                                {timestamp}
                              </div>
                            </div>
                          </div>
                        </div>
                      </Card>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </Card>
    </div>
  )
}
