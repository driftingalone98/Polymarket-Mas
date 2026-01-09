"use client"

import type React from "react"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { login } from "@/lib/api"

interface LoginPageProps {
  onLogin: (username: string) => void
}

export default function LoginPage({ onLogin }: LoginPageProps) {
  const [username, setUsername] = useState("")
  const [password, setPassword] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState("")

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError("")

    if (!username || !password) {
      setError("请输入账号和密码")
      return
    }

    setIsLoading(true)

    try {
      // 调用真实的登录 API
      const response = await login({ username, password })
      // 登录成功，token 已自动保存到 localStorage
      onLogin(response.username)
    } catch (err) {
      // 处理登录错误
      const errorMessage = err instanceof Error ? err.message : "登录失败，请重试"
      setError(errorMessage)
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#0a0e1a] flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        {/* Logo和标题 */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-gradient-to-br from-[#0066cc] to-[#00a3e0] mb-4">
            <svg className="w-8 h-8 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
              />
            </svg>
          </div>
          <h1 className="text-3xl font-bold text-[#f8fafc] mb-2">Polymarket共识决策交易系统</h1>
          <p className="text-[#94a3b8]">预测交易系统</p>
        </div>

        {/* 登录表单 */}
        <div className="bg-[#111827] border border-[#1e293b] rounded-lg p-8">
          <h2 className="text-xl font-semibold text-[#f8fafc] mb-6">登录系统</h2>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label htmlFor="username" className="block text-sm font-medium text-[#94a3b8] mb-2">
                账号
              </label>
              <Input
                id="username"
                type="text"
                placeholder="请输入账号"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                disabled={isLoading}
                className="bg-[#1a2332] border-[#334155] text-[#f8fafc] placeholder:text-[#64748b] focus:border-[#0066cc] focus:ring-[#0066cc]"
              />
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-[#94a3b8] mb-2">
                密码
              </label>
              <Input
                id="password"
                type="password"
                placeholder="请输入密码"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={isLoading}
                className="bg-[#1a2332] border-[#334155] text-[#f8fafc] placeholder:text-[#64748b] focus:border-[#0066cc] focus:ring-[#0066cc]"
              />
            </div>

            {error && (
              <div className="bg-red-500/10 border border-red-500/20 rounded-md p-3">
                <p className="text-sm text-red-400">{error}</p>
              </div>
            )}

            <Button
              type="submit"
              disabled={isLoading}
              className="w-full bg-gradient-to-r from-[#0066cc] to-[#00a3e0] hover:from-[#004d99] hover:to-[#0066cc] text-white font-medium py-2.5 rounded-lg transition-all duration-200"
            >
              {isLoading ? (
                <div className="flex items-center justify-center gap-2">
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>登录中...</span>
                </div>
              ) : (
                "登录"
              )}
            </Button>
          </form>

          {/* 提示信息 */}
          <div className="mt-6 pt-6 border-t border-[#1e293b]">
            <p className="text-xs text-[#64748b] text-center">
              
              <br />
              多智能代理预测交易系统
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
