"use client"

import { Card } from "@/components/ui/card"
import { ArrowLeft, ExternalLink, TrendingUp, Building2, MessageSquare, Globe, LineChart } from "lucide-react"
import type { DataSource } from "@/types/dashboard"

interface DataSummaryProps {
  dataType: string
  onBack: () => void
}

const getDataSourcesByType = (type: string): DataSource[] => {
  const sources: Record<string, DataSource[]> = {
    财报数据: [
      {
        id: "ds1",
        name: "NVIDIA官方财报",
        type: "financial",
        url: "https://investor.nvidia.com/financial-info/quarterly-results",
        icon: "building",
        description: "NVIDIA Q3 2024财报，营收181亿美元，同比增长206%",
        itemCount: 12,
        lastUpdate: new Date(Date.now() - 86400000).toISOString(),
        reliability: 0.98,
      },
      {
        id: "ds2",
        name: "美联储经济数据",
        type: "government",
        url: "https://www.federalreserve.gov/data.htm",
        icon: "landmark",
        description: "美联储FRED数据库，包含宏观经济指标、利率政策和市场流动性数据",
        itemCount: 45,
        lastUpdate: new Date(Date.now() - 172800000).toISOString(),
        reliability: 0.99,
      },
      {
        id: "ds3",
        name: "Bloomberg Terminal",
        type: "financial",
        url: "https://bloomberg.com/quote/NVDA:US",
        icon: "chart",
        description: "实时股价、财务指标和分析师评级数据",
        itemCount: 28,
        lastUpdate: new Date(Date.now() - 3600000).toISOString(),
        reliability: 0.95,
      },
    ],
    新闻媒体: [
      {
        id: "ds4",
        name: "纽约时报（NYT）",
        type: "news",
        url: "https://www.nytimes.com/section/technology",
        icon: "newspaper",
        description: "科技行业深度报道和NVIDIA相关新闻分析",
        itemCount: 34,
        lastUpdate: new Date(Date.now() - 7200000).toISOString(),
        reliability: 0.92,
      },
      {
        id: "ds5",
        name: "TechCrunch",
        type: "news",
        url: "https://techcrunch.com/tag/nvidia",
        icon: "news",
        description: "科技创业和创新领域的最新动态",
        itemCount: 56,
        lastUpdate: new Date(Date.now() - 14400000).toISOString(),
        reliability: 0.88,
      },
      {
        id: "ds6",
        name: "Reuters",
        type: "news",
        url: "https://www.reuters.com/technology",
        icon: "globe",
        description: "全球科技新闻和市场动态报道",
        itemCount: 42,
        lastUpdate: new Date(Date.now() - 21600000).toISOString(),
        reliability: 0.94,
      },
    ],
    社交媒体: [
      {
        id: "ds7",
        name: "Reddit - r/wallstreetbets",
        type: "social",
        url: "https://www.reddit.com/r/wallstreetbets",
        icon: "message",
        description: "散户投资者讨论热点，NVIDIA相关帖子和市场情绪分析",
        itemCount: 1250,
        lastUpdate: new Date(Date.now() - 1800000).toISOString(),
        reliability: 0.68,
      },
      {
        id: "ds8",
        name: "Reddit - r/stocks",
        type: "social",
        url: "https://www.reddit.com/r/stocks",
        icon: "message",
        description: "股票投资社区关于NVIDIA的理性讨论和分析",
        itemCount: 890,
        lastUpdate: new Date(Date.now() - 3600000).toISOString(),
        reliability: 0.72,
      },
      {
        id: "ds9",
        name: "Twitter/X 实时讨论",
        type: "social",
        url: "https://twitter.com/search?q=NVIDIA",
        icon: "twitter",
        description: "实时社交媒体讨论和市场情绪追踪",
        itemCount: 4500,
        lastUpdate: new Date(Date.now() - 900000).toISOString(),
        reliability: 0.65,
      },
    ],
    市场数据: [
      {
        id: "ds10",
        name: "Polymarket 预测市场",
        type: "prediction",
        url: "https://polymarket.com",
        icon: "target",
        description: "去中心化预测市场，11月底最大市值公司的实时投注赔率和概率分布",
        itemCount: 15,
        lastUpdate: new Date(Date.now() - 1800000).toISOString(),
        reliability: 0.85,
      },
      {
        id: "ds11",
        name: "CBOE VIX指数",
        type: "financial",
        url: "https://cboe.com/tradable_products/vix",
        icon: "activity",
        description: "市场波动率指数，反映投资者恐慌程度",
        itemCount: 1,
        lastUpdate: new Date(Date.now() - 3600000).toISOString(),
        reliability: 0.96,
      },
      {
        id: "ds12",
        name: "Options Flow Data",
        type: "financial",
        url: "https://unusualwhales.com",
        icon: "trending",
        description: "期权流向数据，大额订单和机构动向追踪",
        itemCount: 67,
        lastUpdate: new Date(Date.now() - 7200000).toISOString(),
        reliability: 0.82,
      },
    ],
  }

  return sources[type] || []
}

const getIconComponent = (iconName?: string) => {
  switch (iconName) {
    case "building":
      return Building2
    case "landmark":
      return Building2
    case "chart":
    case "trending":
      return TrendingUp
    case "newspaper":
    case "news":
    case "globe":
      return Globe
    case "message":
    case "twitter":
      return MessageSquare
    case "target":
    case "activity":
      return LineChart
    default:
      return Globe
  }
}

export default function DataSummary({ dataType, onBack }: DataSummaryProps) {
  const dataSources = getDataSourcesByType(dataType)

  const getTypeColor = (type: string) => {
    switch (type) {
      case "news":
        return "text-[#60a5fa] bg-[#60a5fa]/10"
      case "financial":
        return "text-[#10b981] bg-[#10b981]/10"
      case "social":
        return "text-[#f59e0b] bg-[#f59e0b]/10"
      case "prediction":
        return "text-[#a78bfa] bg-[#a78bfa]/10"
      case "government":
        return "text-[#06b6d4] bg-[#06b6d4]/10"
      default:
        return "text-[#64748b] bg-[#64748b]/10"
    }
  }

  const getTypeLabel = (type: string) => {
    const labels: Record<string, string> = {
      news: "新闻媒体",
      financial: "财经数据",
      social: "社交媒体",
      prediction: "预测市场",
      government: "政府数据",
    }
    return labels[type] || type
  }

  return (
    <div className="space-y-6">
      {/* 页头 */}
      <div className="flex items-center gap-4">
        <button
          onClick={onBack}
          className="p-2 rounded-lg bg-[#1a2332] border border-[#1e293b] hover:border-[#0066cc]/50 transition-colors"
        >
          <ArrowLeft className="w-5 h-5 text-[#94a3b8]" />
        </button>
        <div>
          <h2 className="text-2xl font-bold text-[#f8fafc]">{dataType}</h2>
          <p className="text-sm text-[#64748b] mt-1">
            共 {dataSources.length} 个数据源 · 最后更新于{" "}
            {dataSources[0]?.lastUpdate ? new Date(dataSources[0].lastUpdate).toLocaleString("zh-CN") : "未知"}
          </p>
        </div>
      </div>

      {/* 数据源统计 */}
      <Card className="bg-[#111827] border-[#1e293b] p-6">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">数据源总数</div>
            <div className="text-2xl font-bold text-[#00a3e0]">{dataSources.length}</div>
          </div>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">数据条目</div>
            <div className="text-2xl font-bold text-[#f8fafc]">
              {dataSources.reduce((sum, ds) => sum + (ds.itemCount || 0), 0)}
            </div>
          </div>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">平均可靠度</div>
            <div className="text-2xl font-bold text-[#10b981]">
              {((dataSources.reduce((sum, ds) => sum + (ds.reliability || 0), 0) / dataSources.length) * 100).toFixed(
                0,
              )}
              %
            </div>
          </div>
          <div className="bg-[#1a2332] rounded-lg p-4">
            <div className="text-sm text-[#64748b] mb-1">数据类型</div>
            <div className="text-2xl font-bold text-[#f8fafc]">{new Set(dataSources.map((ds) => ds.type)).size}</div>
          </div>
        </div>
      </Card>

      {/* 数据源列表 */}
      <div className="space-y-4">
        {dataSources.map((source) => {
          const IconComponent = getIconComponent(source.icon)

          return (
            <Card key={source.id} className="bg-[#111827] border-[#1e293b] hover:border-[#0066cc]/50 transition-all">
              <div className="p-6">
                <div className="flex items-start gap-4">
                  {/* 图标 */}
                  <div className="w-12 h-12 rounded-lg bg-[#0066cc]/10 flex items-center justify-center flex-shrink-0">
                    <IconComponent className="w-6 h-6 text-[#0066cc]" />
                  </div>

                  {/* 内容 */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between mb-2">
                      <div className="flex-1">
                        <h3 className="text-lg font-bold text-[#f8fafc] mb-1">{source.name}</h3>
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className={`px-2 py-0.5 rounded text-xs font-medium ${getTypeColor(source.type)}`}>
                            {getTypeLabel(source.type)}
                          </span>
                          {source.reliability && (
                            <span className="text-xs text-[#64748b]">
                              可靠度: <span className="text-[#10b981]">{(source.reliability * 100).toFixed(0)}%</span>
                            </span>
                          )}
                        </div>
                      </div>
                      <a
                        href={source.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-2 rounded-lg bg-[#1a2332] hover:bg-[#0066cc]/10 border border-[#1e293b] hover:border-[#0066cc]/50 transition-colors flex-shrink-0"
                      >
                        <ExternalLink className="w-4 h-4 text-[#64748b] hover:text-[#0066cc]" />
                      </a>
                    </div>

                    <p className="text-sm text-[#94a3b8] mb-3">{source.description}</p>

                    <div className="flex items-center gap-4 text-xs text-[#64748b]">
                      {source.itemCount && (
                        <span>
                          数据条目: <span className="text-[#f8fafc] font-medium">{source.itemCount}</span>
                        </span>
                      )}
                      {source.lastUpdate && (
                        <>
                          <span>·</span>
                          <span>最后更新: {new Date(source.lastUpdate).toLocaleString("zh-CN")}</span>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            </Card>
          )
        })}
      </div>
    </div>
  )
}
