"use client"

import type { Topic } from "@/types/dashboard"
import { Badge } from "@/components/ui/badge"

interface TopicListProps {
  topics: Topic[]
  selectedTopic: Topic | null
  onSelectTopic: (topic: Topic) => void
}

const statusConfig = {
  running: { label: "运行中", color: "bg-[#3b82f6] text-white" },
  completed: { label: "已完成", color: "bg-[#10b981] text-white" },
  error: { label: "异常", color: "bg-[#ef4444] text-white" },
  idle: { label: "待启动", color: "bg-[#6b7280] text-white" },
}

export default function TopicList({ topics, selectedTopic, onSelectTopic }: TopicListProps) {
  return (
    <div className="bg-[#111827] border border-[#1e293b] rounded-lg overflow-hidden">
      <div className="p-4 border-b border-[#1e293b] bg-[#1a2332]">
        <h2 className="text-lg font-semibold text-[#f8fafc]">{"EVENT机会检测列表"}</h2>
        <p className="text-sm text-[#64748b] mt-1">{`共 ${topics.length} 个机会`}</p>
      </div>

      <div className="divide-y divide-[#1e293b] max-h-[calc(100vh-300px)] overflow-y-auto">
        {topics.map((topic) => {
          const isSelected = selectedTopic?.id === topic.id
          const statusInfo = statusConfig[topic.status]

          return (
            <button
              key={topic.id}
              onClick={() => onSelectTopic(topic)}
              className={`w-full p-4 text-left transition-colors hover:bg-[#1a2332] ${
                isSelected ? "bg-[#1a2332] border-l-4 border-[#0066cc]" : ""
              }`}
            >
              <div className="flex items-start justify-between gap-3 mb-2">
                <h3 className="text-sm font-medium text-[#f8fafc] line-clamp-2 flex-1">{topic.title}</h3>
                <Badge className={`${statusInfo.color} text-xs shrink-0`}>{statusInfo.label}</Badge>
              </div>

              <div className="space-y-2">
                <div className="flex items-center gap-2 text-xs text-[#64748b]">
                  <span>{"置信度:"}</span>
                  <span className="text-[#00a3e0] font-medium">{(topic.confidence * 100).toFixed(0)}%</span>
                  <span className="mx-1">{"•"}</span>
                  <span>{"新闻:"}</span>
                  <span className="text-[#f8fafc]">{topic.newsCount}</span>
                </div>

                <div className="w-full bg-[#1e293b] rounded-full h-1.5 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-[#0066cc] to-[#00a3e0] transition-all duration-500"
                    style={{ width: `${topic.progress}%` }}
                  />
                </div>

                <div className="text-xs text-[#64748b]">{new Date(topic.lastUpdate).toLocaleString("zh-CN")}</div>
              </div>
            </button>
          )
        })}
      </div>
    </div>
  )
}
