import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import type { Topic } from "@/types/dashboard"

interface StrategyRecommendationProps {
  topic: Topic
}

const mockStrategies = [
  {
    id: "1",
    type: "BUY",
    confidence: 0.85,
    reasoning: "基于最新财报数据和市场情绪分析，该公司基本面强劲，技术指标显示上涨趋势",
    riskLevel: "medium",
    expectedReturn: "+12-18%",
    timeframe: "3-6个月",
  },
  {
    id: "2",
    type: "HOLD",
    confidence: 0.72,
    reasoning: "当前市场波动较大，建议保持观望，等待更明确的信号",
    riskLevel: "low",
    expectedReturn: "+5-10%",
    timeframe: "1-3个月",
  },
]

const typeConfig = {
  BUY: { label: "买入", color: "bg-[#10b981] text-white" },
  SELL: { label: "卖出", color: "bg-[#ef4444] text-white" },
  HOLD: { label: "持有", color: "bg-[#f59e0b] text-white" },
}

const riskConfig = {
  low: { label: "低风险", color: "text-[#10b981]" },
  medium: { label: "中风险", color: "text-[#f59e0b]" },
  high: { label: "高风险", color: "text-[#ef4444]" },
}

export default function StrategyRecommendation({ topic }: StrategyRecommendationProps) {
  return (
    <Card className="bg-[#111827] border-[#1e293b] p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-[#f8fafc]">{"策略建议"}</h3>
        <Badge variant="outline" className="text-[#00a3e0] border-[#00a3e0]">
          {"AI 生成"}
        </Badge>
      </div>

      <div className="space-y-4 max-h-[400px] overflow-y-auto pr-2">
        {mockStrategies.map((strategy) => {
          const typeInfo = typeConfig[strategy.type as keyof typeof typeConfig]
          const riskInfo = riskConfig[strategy.riskLevel as keyof typeof riskConfig]

          return (
            <div key={strategy.id} className="bg-[#1a2332] rounded-lg p-4 border border-[#1e293b]">
              <div className="flex items-start justify-between mb-3">
                <Badge className={`${typeInfo.color} text-sm`}>{typeInfo.label}</Badge>
                <div className="text-right">
                  <div className="text-xs text-[#64748b] mb-1">{"置信度"}</div>
                  <div className="text-lg font-bold text-[#00a3e0]">{(strategy.confidence * 100).toFixed(0)}%</div>
                </div>
              </div>

              <p className="text-sm text-[#94a3b8] mb-4 leading-relaxed">{strategy.reasoning}</p>

              <div className="grid grid-cols-3 gap-3 pt-3 border-t border-[#1e293b]">
                <div>
                  <div className="text-xs text-[#64748b] mb-1">{"风险等级"}</div>
                  <div className={`text-sm font-medium ${riskInfo.color}`}>{riskInfo.label}</div>
                </div>
                <div>
                  <div className="text-xs text-[#64748b] mb-1">{"预期收益"}</div>
                  <div className="text-sm font-medium text-[#10b981]">{strategy.expectedReturn}</div>
                </div>
                <div>
                  <div className="text-xs text-[#64748b] mb-1">{"时间框架"}</div>
                  <div className="text-sm font-medium text-[#f8fafc]">{strategy.timeframe}</div>
                </div>
              </div>
            </div>
          )
        })}

        <div className="bg-[#0066cc]/10 border border-[#0066cc]/30 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <svg
              className="w-5 h-5 text-[#00a3e0] shrink-0 mt-0.5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            <div className="text-sm text-[#94a3b8] leading-relaxed">
              <span className="font-medium text-[#f8fafc]">{"归因分析: "}</span>
              {"策略建议基于多源数据融合分析，包括新闻情绪、市场数据、历史表现等多个维度。系统持续学习并优化预测模型。"}
            </div>
          </div>
        </div>
      </div>
    </Card>
  )
}
