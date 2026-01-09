export interface Topic {
  id: string
  title: string
  status: "running" | "completed" | "error" | "idle"
  progress: number
  dataCollectionStatus: "active" | "completed" | "error" | "idle"
  newsCount: number
  sourcesCount: number
  lastUpdate: string
  confidence: number
  prediction: string
  agents: Agent[]
  researchProcess?: ResearchStep[]
  strategyProcess?: StrategyStep[]
  strategy?: StrategyDetail
  strategies?: StrategyItem[]
}

export interface Agent {
  name: string
  status: "active" | "running" | "completed" | "error" | "idle"
  progress: number
}

export interface NewsItem {
  id: string
  title: string
  source: string
  time: string
  sentiment: "positive" | "negative" | "neutral"
  relevance: number
}

export interface Strategy {
  id: string
  type: "BUY" | "SELL" | "HOLD"
  confidence: number
  reasoning: string
  riskLevel: "low" | "medium" | "high"
  expectedReturn: string
  timeframe: string
}

export interface ResearchStep {
  id: string
  phase: string
  status: "completed" | "running" | "pending"
  timestamp: string
  details: string
  sources?: string[]
  metrics?: {
    precision: number
    recall: number
  }
  sentiment?: {
    positive: number
    neutral: number
    negative: number
  }
  events?: string[]
  newsLinks?: NewsLink[]
  eventSummaries?: EventSummary[]
}

export interface NewsLink {
  id: string
  title: string
  source: string
  url: string
  relevance: number
  timestamp: string
  sentiment: "positive" | "negative" | "neutral"
}

export interface StrategyStep {
  id: string
  phase: string
  agent: string
  status: "completed" | "running" | "pending"
  timestamp: string
  output: string
  confidence: number
  patterns?: string[]
  risks?: Array<{
    type: string
    level: "low" | "medium" | "high"
    impact: number
  }>
}

export interface StrategyDetail {
  action: "BUY" | "SELL" | "HOLD"
  confidence: number
  reasoning: string
  riskLevel: "low" | "medium" | "high"
  expectedReturn: string
  timeframe: string
  entryPrice: string
  targetPrice: string
  stopLoss: string
  positionSize: string
  keyFactors: Array<{
    factor: string
    score: number
    trend: "up" | "down" | "neutral"
  }>
}

export interface EventSummary {
  id: string
  title: string
  summary: string
  sourceUrls: Array<{
    title: string
    url: string
    source: string
  }>
  timestamp: string
  relevance: number
}

export interface StrategyItem {
  id: string
  predictions: {
    yes: PredictionOption
    no: PredictionOption
  }
  timestamp: string
  runStatus?: 'running' | 'completed' | 'failed'
  selectedOption?: string | null
  confidence?: number | null
  riskLevel?: 'low' | 'medium' | 'high' | null
  expectedReturn?: string | null
  researchSteps?: ResearchStep[]
  agentExecutionFlow?: AgentExecution[]
}

export interface PredictionOption {
  action: "BUY" | "SELL" | "HOLD"
  confidence: number
  reasoning: string
  riskLevel: "low" | "medium" | "high"
  expectedReturn: string
  timeframe: string
  entryPrice: string
  targetPrice: string
  stopLoss: string
  positionSize: string
  keyFactors?: Array<{
    factor: string
    score: number
    trend: "up" | "down" | "neutral"
  }>
  eventSummaries?: EventSummary[]
  customRules?: string
  result?: string
}

export interface AgentExecution {
  id: string
  agentName: string
  description: string
  status: "completed" | "running" | "error" | "pending"
  startTime: string
  endTime?: string
  progress: number
  output?: string
  metrics?: Record<string, string | number>
  dataSources?: Array<{
    id: string
    name: string
    type: string
    url: string
    icon?: string
    description?: string
  }>
}

export interface DataSource {
  id: string
  name: string
  type: "news" | "financial" | "social" | "prediction" | "government"
  url: string
  icon?: string
  description?: string
  itemCount?: number
  lastUpdate?: string
  reliability?: number
}
