import type { Topic } from "@/types/dashboard"

interface SystemOverviewProps {
  topics: Topic[]
}

export default function SystemOverview({ topics }: SystemOverviewProps) {
  const runningCount = topics.filter((t) => t.status === "running").length
  const completedCount = topics.filter((t) => t.status === "completed").length
  const errorCount = topics.filter((t) => t.status === "error").length
  const avgConfidence = topics.reduce((sum, t) => sum + t.confidence, 0) / topics.length

  const stats = [
    { label: "运行中机会", value: runningCount, color: "text-[#3b82f6]", bgColor: "bg-[#3b82f6]/10" },
    { label: "已完成机会", value: completedCount, color: "text-[#10b981]", bgColor: "bg-[#10b981]/10" },
    { label: "异常机会", value: errorCount, color: "text-[#ef4444]", bgColor: "bg-[#ef4444]/10" },
    {
      label: "平均置信度",
      value: `${(avgConfidence * 100).toFixed(0)}%`,
      color: "text-[#0066cc]",
      bgColor: "bg-[#0066cc]/10",
    },
  ]

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {stats.map((stat, index) => (
        <div
          key={index}
          className="bg-[#111827] border border-[#1e293b] rounded-lg p-4 hover:border-[#334155] transition-colors animate-slide-in"
          style={{ animationDelay: `${index * 50}ms` }}
        >
          <div className={`inline-flex items-center justify-center w-10 h-10 rounded-lg ${stat.bgColor} mb-3`}>
            <span className={`text-lg font-bold ${stat.color}`}>
              {typeof stat.value === "number" ? stat.value : stat.value}
            </span>
          </div>
          <div className="text-2xl font-bold text-[#f8fafc] mb-1">{stat.value}</div>
          <div className="text-sm text-[#64748b]">{stat.label}</div>
        </div>
      ))}
    </div>
  )
}
