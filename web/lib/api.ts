/**
 * API 客户端工具
 * 处理 API 调用、token 管理和错误处理
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://192.168.195.200:3000';

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  token: string;
  username: string;
}

export interface ApiErrorResponse {
  error: string;
}

/**
 * 机会列表项（API 返回格式）
 */
export interface OpportunityListItem {
  id: number;
  polymarketId: string;
  title: string;
  possibleResults: string[]; // 可选结果列表
  lastRunTime: string | null;
  confidence: number | null;
  lastSelectedOption: string | null; // 最后一次运行 AI 选择的选项
  runStatus: string;
  lastRunNewsCount: number | null;
  lastRunDataSource: string | null;
}

/**
 * 机会运行列表项（API 返回格式）
 */
export interface OpportunityRunItem {
  id: number;
  runTime: string;
  confidence: number | null;
  selectedOption: string | null; // AI 选择的选项
  runStatus: string;
  newsCount: number | null;
  dataSource: string | null;
  report: string | null;
}

/**
 * Agent 运行项（API 返回格式）
 */
export interface OpportunityAgentRunItem {
  id: number;
  source: string;
  runStatus: string;
  newsCount: number | null;
  dataSource: string | null;
  report: string | null;
  streamlitUrl: string | null;
}

/**
 * 机会运行详情（API 返回格式）
 */
export interface OpportunityRunDetail extends OpportunityRunItem {
  agentRuns: OpportunityAgentRunItem[];
}

/**
 * Agent 运行日志项（API 返回格式）
 */
export interface AgentRunLogItem {
  id: number;
  agentRunId: number;
  logLevel: string;
  message: string;
  timestamp: string;
  createdAt: string;
}

/**
 * 获取存储的 token
 */
export function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('auth_token');
}

/**
 * 保存 token
 */
export function setToken(token: string): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem('auth_token', token);
}

/**
 * 清除 token
 */
export function clearToken(): void {
  if (typeof window === 'undefined') return;
  localStorage.removeItem('auth_token');
}

/**
 * 获取认证请求头
 */
function getAuthHeaders(): HeadersInit {
  const token = getToken();
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
  };
  
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  
  return headers;
}

/**
 * API 错误类，包含状态码和错误信息
 */
export class ApiError extends Error {
  status: number;
  data?: any;

  constructor(message: string, status: number, data?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

/**
 * 处理 API 响应
 */
async function handleResponse<T>(response: Response): Promise<T> {
  const contentType = response.headers.get('content-type');
  const isJson = contentType?.includes('application/json');
  
  if (!response.ok) {
    if (isJson) {
      const errorData = await response.json();
      // 优先使用 message 字段，如果没有则使用 error 字段
      const errorMessage = (errorData as any).message || (errorData as ApiErrorResponse).error || `HTTP error! status: ${response.status}`;
      // 抛出包含状态码的错误，方便前端处理
      throw new ApiError(errorMessage, response.status, errorData);
    } else {
      throw new ApiError(`HTTP error! status: ${response.status}`, response.status);
    }
  }
  
  if (isJson) {
    return response.json();
  }
  
  return response.text() as unknown as T;
}

/**
 * API 请求封装
 */
async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  
  const config: RequestInit = {
    ...options,
    headers: {
      ...getAuthHeaders(),
      ...options.headers,
    },
  };
  
  const response = await fetch(url, config);
  // handleResponse 会抛出 ApiError，需要让它继续传播
  return handleResponse<T>(response);
}

/**
 * 登录 API
 */
export async function login(credentials: LoginRequest): Promise<LoginResponse> {
  const response = await apiRequest<LoginResponse>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify(credentials),
  });
  
  // 登录成功后保存 token 和用户名
  if (response.token) {
    setToken(response.token);
  }
  if (response.username && typeof window !== 'undefined') {
    localStorage.setItem('username', response.username);
  }
  
  return response;
}

/**
 * 登出
 */
export function logout(): void {
  clearToken();
  if (typeof window !== 'undefined') {
    localStorage.removeItem('username');
  }
}

/**
 * 检查是否已登录
 */
export function isAuthenticated(): boolean {
  return getToken() !== null;
}

/**
 * 获取机会列表
 */
export async function getOpportunities(): Promise<OpportunityListItem[]> {
  return apiRequest<OpportunityListItem[]>('/api/opportunities', {
    method: 'GET',
  });
}

/**
 * 获取机会运行列表
 */
export async function getOpportunityRuns(opportunityId: number): Promise<OpportunityRunItem[]> {
  return apiRequest<OpportunityRunItem[]>(`/api/opportunities/${opportunityId}/runs`, {
    method: 'GET',
  });
}

/**
 * 获取机会运行详情
 */
export async function getOpportunityRunDetail(runId: number): Promise<OpportunityRunDetail> {
  return apiRequest<OpportunityRunDetail>(`/api/opportunity-runs/${runId}`, {
    method: 'GET',
  });
}

/**
 * 获取 Agent 运行日志列表
 */
export async function getAgentRunLogs(
  agentRunId: number,
  options?: {
    limit?: number;
    orderBy?: 'asc' | 'desc';
    shouldDisplay?: number; // 只获取需要显示的日志
  }
): Promise<AgentRunLogItem[]> {
  const params = new URLSearchParams();
  if (options?.limit) {
    params.append('limit', options.limit.toString());
  }
  if (options?.orderBy) {
    params.append('orderBy', options.orderBy);
  }
  if (options?.shouldDisplay !== undefined) {
    params.append('shouldDisplay', options.shouldDisplay.toString());
  }
  const queryString = params.toString();
  const url = `/api/agent-runs/${agentRunId}/logs${queryString ? `?${queryString}` : ''}`;
  return apiRequest<AgentRunLogItem[]>(url, {
    method: 'GET',
  });
}

/**
 * 启动预测响应
 */
export interface StartPredictionResponse {
  success: boolean;
  message: string;
  runId?: number;
}

/**
 * 启动预测错误响应
 */
export interface StartPredictionError {
  error: string;
  message?: string;
  runningRunId?: number;
}

/**
 * 启动某个机会的预测
 */
export async function startPrediction(opportunityId: number): Promise<StartPredictionResponse> {
  return apiRequest<StartPredictionResponse>(`/api/opportunities/${opportunityId}/predict`, {
    method: 'POST',
  });
}

