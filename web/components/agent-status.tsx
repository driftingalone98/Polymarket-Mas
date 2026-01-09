import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"

interface Agent {
  name: string
  status: "active" | "running" | "completed" | "error" | "idle"
  progress: number
}

interface AgentStatusProps {
  agents: Agent[]
}

const statusConfig = {
  active: { label: "活跃", color: "bg-[#10b981]", textColor: "text-[#10b981]" },
  running: { label: "运行中", color: "bg-[#3b82f6]", textColor: "text-[#3b82f6]" },
  completed: { label: "已完成", color: "bg-[#6b7280]", textColor: "text-[#6b7280]" },
  error: { label: "异常", color: "bg-[#ef4444]", textColor: "text-[#ef4444]" },
  idle: { label: "待机", color: "bg-[#64748b]", textColor: "text-[#64748b]" },
}

export default function AgentStatus({ agents }: AgentStatusProps) {
  return (
    <Card className="bg-[#111827] border-[#1e293b] p-6">
      <h3 className="text-lg font-semibold text-[#f8fafc] mb-4">{"智能代理状态"}</h3>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {agents.map((agent, index) => {
          const statusInfo = statusConfig[agent.status]

          return (
            <div
              key={index}
              className="bg-[#1a2332] rounded-lg p-4 border border-[#1e293b] hover:border-[#334155] transition-colors"
            >
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-3">
                  <div
                    className={`w-2 h-2 rounded-full ${statusInfo.color} ${
                      agent.status === "active" || agent.status === "running" ? "animate-pulse-glow" : ""
                    }`}
                  />
                  <span className="font-medium text-[#f8fafc]">{agent.name}</span>
                </div>
                <Badge variant="outline" className={`${statusInfo.textColor} border-current text-xs`}>
                  {statusInfo.label}
                </Badge>
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-[#64748b]">{"进度"}</span>
                  <span className={`font-medium ${statusInfo.textColor}`}>{agent.progress}%</span>
                </div>
                <div className="w-full bg-[#1e293b] rounded-full h-2 overflow-hidden">
                  <div
                    className={`h-full ${statusInfo.color} transition-all duration-500`}
                    style={{ width: `${agent.progress}%` }}
                  />
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </Card>
  )
}
