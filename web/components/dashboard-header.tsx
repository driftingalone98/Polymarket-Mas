"use client"

import { useState, useEffect } from "react"
import { Button } from "@/components/ui/button"

interface DashboardHeaderProps {
  username?: string
  onLogout?: () => void
}

export default function DashboardHeader({ username, onLogout }: DashboardHeaderProps) {
  const [currentTime, setCurrentTime] = useState(new Date())

  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000)
    return () => clearInterval(timer)
  }, [])

  return (
    <header className="bg-[#111827] border-b border-[#1e293b] sticky top-0 z-50 backdrop-blur-sm bg-opacity-95">
      <div className="container mx-auto px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-br from-[#0066cc] to-[#00a3e0] rounded-lg flex items-center justify-center">
                <svg className="w-6 h-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                  />
                </svg>
              </div>
              <div>
                <h1 className="text-xl font-bold text-[#f8fafc]">{"基于多智能体的Polymarket共识决策交易系统"}</h1>
                <p className="text-sm text-[#64748b]">{"Polymarket 智能交易监控平台"}</p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-[#10b981] animate-pulse-glow"></div>
              <span className="text-sm text-[#94a3b8]">{"系统运行中"}</span>
            </div>

            {username && (
              <div className="flex items-center gap-3">
                <div className="flex items-center gap-2 px-3 py-1.5 bg-[#1a2332] rounded-lg border border-[#334155]">
                  <svg className="w-4 h-4 text-[#64748b]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
                    />
                  </svg>
                  <span className="text-sm text-[#f8fafc]">{username}</span>
                </div>
                {onLogout && (
                  <Button
                    onClick={onLogout}
                    variant="outline"
                    size="sm"
                    className="border-[#334155] text-[#94a3b8] hover:bg-[#1a2332] hover:text-[#f8fafc]"
                  >
                    登出
                  </Button>
                )}
              </div>
            )}

            <div className="text-right">
              <div className="text-sm font-mono text-[#f8fafc]">
                {currentTime.toLocaleTimeString("zh-CN", { hour12: false })}
              </div>
              <div className="text-xs text-[#64748b]">
                {currentTime.toLocaleDateString("zh-CN", { year: "numeric", month: "long", day: "numeric" })}
              </div>
            </div>
          </div>
        </div>
      </div>
    </header>
  )
}
