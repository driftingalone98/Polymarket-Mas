"use client"

import { useState, useEffect } from "react"
import DashboardHeader from "@/components/dashboard-header"
import TopicList from "@/components/topic-list"
import TopicDetail from "@/components/topic-detail"
import StrategyDetail from "@/components/strategy-detail"
import DataSummary from "@/components/data-summary"
import RunDetail from "@/components/run-detail"
import LoginPage from "@/components/login-page"
import { isAuthenticated, logout as apiLogout, getOpportunities } from "@/lib/api"
import { mapOpportunitiesToTopics } from "@/lib/opportunity-mapper"
import type { Topic, StrategyItem } from "@/types/dashboard"
  

export default function DashboardPage() {
  const [isLoggedIn, setIsLoggedIn] = useState(false)
  const [username, setUsername] = useState<string>("")
  const [topics, setTopics] = useState<Topic[]>([])
  const [isLoadingTopics, setIsLoadingTopics] = useState(false)
  const [topicsError, setTopicsError] = useState<string>("")
  const [selectedTopic, setSelectedTopic] = useState<Topic | null>(null)
  const [selectedStrategy, setSelectedStrategy] = useState<{
    strategy: StrategyItem
    option: "yes" | "no"
  } | null>(null)
  const [selectedDataSource, setSelectedDataSource] = useState<{
    name: string
    type: string
  } | null>(null)
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null)

  // 检查登录状态
  useEffect(() => {
    const checkAuth = () => {
      if (isAuthenticated()) {
        setIsLoggedIn(true)
        // 可以从 token 中解析用户名，或从 localStorage 读取
        const storedUsername = localStorage.getItem('username') || ""
        setUsername(storedUsername)
      }
    }
    
    checkAuth()
  }, [])

  // 加载机会列表
  useEffect(() => {
    if (!isLoggedIn) return

    const loadOpportunities = async () => {
      setIsLoadingTopics(true)
      setTopicsError("")
      
      try {
        const opportunities = await getOpportunities()
        const mappedTopics = mapOpportunitiesToTopics(opportunities)
        setTopics(mappedTopics)
      } catch (error) {
        const errorMessage = error instanceof Error ? error.message : "加载机会列表失败"
        setTopicsError(errorMessage)
        console.error("加载机会列表失败:", error)
      } finally {
        setIsLoadingTopics(false)
      }
    }

    loadOpportunities()
  }, [isLoggedIn])

  const handleLogin = (loggedInUsername: string) => {
    setIsLoggedIn(true)
    setUsername(loggedInUsername)
    // 保存用户名到 localStorage（可选）
    localStorage.setItem('username', loggedInUsername)
  }

  const handleLogout = () => {
    apiLogout()
    setIsLoggedIn(false)
    setUsername("")
    localStorage.removeItem('username')
  }

  const handleStrategyClick = (strategy: StrategyItem, selectedOption: "yes" | "no") => {
    setSelectedStrategy({ strategy, option: selectedOption })
    setSelectedDataSource(null)
  }

  const handleBackToTopic = () => {
    setSelectedStrategy(null)
    setSelectedDataSource(null)
  }

  const handleDataSourceClick = (name: string, type: string) => {
    setSelectedDataSource({ name, type })
  }

  const handleBackToStrategy = () => {
    setSelectedDataSource(null)
  }

  const handleRunDetailClick = (runId: number) => {
    setSelectedRunId(runId)
    setSelectedStrategy(null)
    setSelectedDataSource(null)
  }

  const handleBackFromRunDetail = () => {
    setSelectedRunId(null)
  }

  const handleTopicClickFromRunDetail = (topic: Topic) => {
    setSelectedRunId(null)
    setSelectedTopic(topic)
    setSelectedStrategy(null)
    setSelectedDataSource(null)
  }

  if (!isLoggedIn) {
    return <LoginPage onLogin={handleLogin} />
  }

  return (
    <div className="min-h-screen bg-[#0a0e1a]">
      <DashboardHeader username={username} onLogout={handleLogout} />

      <main className="container mx-auto px-6 py-6 space-y-6">
        {/* <SystemOverview topics={topics} /> */}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1">
            {isLoadingTopics ? (
              <div className="bg-[#111827] border border-[#1e293b] rounded-lg p-8 flex items-center justify-center">
                <div className="text-center">
                  <div className="w-8 h-8 border-2 border-[#0066cc] border-t-transparent rounded-full animate-spin mx-auto mb-4" />
                  <p className="text-[#94a3b8]">加载机会列表中...</p>
                </div>
              </div>
            ) : topicsError ? (
              <div className="bg-[#111827] border border-[#ef4444] rounded-lg p-8">
                <div className="text-center">
                  <p className="text-red-400 mb-2">加载失败</p>
                  <p className="text-sm text-[#64748b]">{topicsError}</p>
                </div>
              </div>
            ) : (
              <TopicList 
                topics={topics} 
                selectedTopic={selectedTopic} 
                onSelectTopic={(topic) => {
                  setSelectedTopic(topic)
                  // 如果当前在运行详情页，点击机会列表时跳转到策略决策页
                  if (selectedRunId) {
                    setSelectedRunId(null)
                    setSelectedStrategy(null)
                    setSelectedDataSource(null)
                  }
                }} 
              />
            )}
          </div>

          <div className="lg:col-span-2">
            {selectedRunId ? (
              <RunDetail 
                runId={selectedRunId} 
                onBack={handleBackFromRunDetail}
              />
            ) : selectedDataSource ? (
              <DataSummary
                dataType={selectedDataSource.type}
                onBack={handleBackToStrategy}
              />
            ) : selectedStrategy ? (
              <StrategyDetail
                strategy={selectedStrategy.strategy}
                selectedOption={selectedStrategy.option}
                onBack={handleBackToTopic}
                onDataSourceClick={handleDataSourceClick}
              />
            ) : selectedTopic ? (
              <TopicDetail 
                topic={selectedTopic} 
                onStrategyClick={handleStrategyClick}
                onRunDetailClick={handleRunDetailClick}
                onPredictionStarted={async () => {
                  // 刷新机会列表
                  try {
                    const opportunities = await getOpportunities()
                    const mappedTopics = mapOpportunitiesToTopics(opportunities)
                    setTopics(mappedTopics)
                    // 更新选中的机会状态
                    const updatedTopic = mappedTopics.find(t => t.id === selectedTopic.id)
                    if (updatedTopic) {
                      setSelectedTopic(updatedTopic)
                    }
                  } catch (error) {
                    console.error("刷新机会列表失败:", error)
                  }
                }}
              />
            ) : (
              <div className="bg-[#111827] border border-[#1e293b] rounded-lg p-12 flex items-center justify-center">
                <div className="text-center">
                  <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-[#1a2332] flex items-center justify-center">
                    <svg className="w-8 h-8 text-[#64748b]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                      />
                    </svg>
                  </div>
                  <p className="text-[#94a3b8] text-lg">选择一个机会查看详细信息</p>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  )
}
