export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  token: string;
  username: string;
}

export interface OpportunityListItem {
  id: number;
  polymarketId: string;
  title: string;
  possibleResults: string[]; // 可选结果列表
  lastRunTime: Date | null;
  confidence: number | null;
  lastSelectedOption: string | null; // 最后一次运行 AI 选择的选项
  runStatus: string;
  lastRunNewsCount: number | null;
  lastRunDataSource: string | null;
}

export interface OpportunityRunItem {
  id: number;
  runTime: Date;
  confidence: number | null;
  selectedOption: string | null; // AI 选择的选项
  runStatus: string;
  newsCount: number | null;
  dataSource: string | null;
  report: string | null;
}

export interface OpportunityRunDetail extends OpportunityRunItem {
  agentRuns: OpportunityAgentRunItem[];
}

export interface OpportunityAgentRunItem {
  id: number;
  source: string;
  runStatus: string;
  newsCount: number | null;
  dataSource: string | null;
  report: string | null;
  streamlitUrl: string | null;
}

export interface StreamlitStatusUpdate {
  runId: number;
  agentRunId: number;
  status: 'running' | 'completed' | 'failed';
  streamlitUrl?: string;
  report?: string;
  newsCount?: number;
}

export interface JwtPayload {
  userId: number;
  username: string;
}

