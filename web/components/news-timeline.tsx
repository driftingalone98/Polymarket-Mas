import { Card } from "@/components/ui/card"

interface NewsTimelineProps {
  topicId: string
}

const mockNews = [
  {
    id: "1",
    title: "NVIDIA发布新一代AI芯片，市值突破新高",
    source: "Bloomberg",
    time: "2小时前",
    sentiment: "positive",
    relevance: 0.95,
  },
  {
    id: "2",
    title: "微软云业务增长超预期，股价上涨3%",
    source: "Reuters",
    time: "4小时前",
    sentiment: "positive",
    relevance: 0.82,
  },
  {
    id: "3",
    title: "苹果iPhone销量低于预期，分析师下调评级",
    source: "CNBC",
    time: "6小时前",
    sentiment: "negative",
    relevance: 0.78,
  },
  {
    id: "4",
    title: "Meta推出新AI模型，挑战OpenAI地位",
    source: "TechCrunch",
    time: "8小时前",
    sentiment: "neutral",
    relevance: 0.71,
  },
]

const sentimentConfig = {
  positive: { color: "text-[#10b981]", bg: "bg-[#10b981]/10", label: "正面" },
  negative: { color: "text-[#ef4444]", bg: "bg-[#ef4444]/10", label: "负面" },
  neutral: { color: "text-[#64748b]", bg: "bg-[#64748b]/10", label: "中性" },
}

export default function NewsTimeline({ topicId }: NewsTimelineProps) {
  return (
    <Card className="bg-[#111827] border-[#1e293b] p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-[#f8fafc]">{"相关新闻动态"}</h3>
        <span className="text-sm text-[#64748b]">{`${mockNews.length} 条新闻`}</span>
      </div>

      <div className="space-y-3 max-h-[400px] overflow-y-auto pr-2">
        {mockNews.map((news) => {
          const sentiment = sentimentConfig[news.sentiment as keyof typeof sentimentConfig]

          return (
            <div
              key={news.id}
              className="bg-[#1a2332] rounded-lg p-4 border border-[#1e293b] hover:border-[#334155] transition-colors cursor-pointer"
            >
              <div className="flex items-start gap-3">
                <div className={`w-1 h-full ${sentiment.bg} rounded-full shrink-0`} />
                <div className="flex-1 min-w-0">
                  <h4 className="text-sm font-medium text-[#f8fafc] mb-2 line-clamp-2">{news.title}</h4>
                  <div className="flex items-center gap-3 text-xs text-[#64748b]">
                    <span className="font-medium text-[#00a3e0]">{news.source}</span>
                    <span>{"•"}</span>
                    <span>{news.time}</span>
                    <span>{"•"}</span>
                    <span className={sentiment.color}>{sentiment.label}</span>
                  </div>
                  <div className="mt-2 flex items-center gap-2">
                    <span className="text-xs text-[#64748b]">{"相关度:"}</span>
                    <div className="flex-1 bg-[#1e293b] rounded-full h-1.5 max-w-[100px]">
                      <div className="h-full bg-[#0066cc] rounded-full" style={{ width: `${news.relevance * 100}%` }} />
                    </div>
                    <span className="text-xs text-[#00a3e0] font-medium">{(news.relevance * 100).toFixed(0)}%</span>
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </Card>
  )
}
