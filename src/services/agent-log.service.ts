import prisma from '../db/client';

/**
 * Agent 运行日志服务
 * 用于记录和管理 Agent 运行过程中的日志
 */

export interface AgentLogData {
  agentRunId: number;
  logLevel?: 'info' | 'warning' | 'error' | 'debug';
  message: string;
  timestamp?: Date;
  shouldDisplay?: boolean; // 是否显示，如果不提供则自动检测
}

/**
 * 创建 Agent 运行日志
 */
export const createAgentLog = async (logData: AgentLogData) => {
  try {
    // 检查 prisma 是否有 agentRunLog 属性
    if (!('agentRunLog' in prisma)) {
      console.warn('AgentRunLog 模型不存在，可能需要重新生成 Prisma 客户端');
      return null;
    }

    // 自动检测是否应该显示（如果未明确指定）
    const shouldDisplay = logData.shouldDisplay !== undefined 
      ? logData.shouldDisplay 
      : shouldDisplayLog(logData.message);

    const log = await (prisma as any).agentRunLog.create({
      data: {
        agentRunId: logData.agentRunId,
        logLevel: logData.logLevel || 'info',
        message: logData.message,
        shouldDisplay,
        timestamp: logData.timestamp || new Date(),
      },
    });
    return log;
  } catch (error: any) {
    // 如果是表不存在的错误，静默处理
    if (
      error?.code === 'P2001' || 
      error?.code === 'P2025' || 
      error?.code === 'P1001' ||
      error?.message?.includes('does not exist') ||
      error?.message?.includes('Unknown model') ||
      error?.message?.includes('Cannot read properties')
    ) {
      // 表可能还未创建，这是正常的，静默处理
      return null;
    }
    console.error('创建 Agent 运行日志失败:', error);
    throw error;
  }
};

/**
 * 批量创建 Agent 运行日志
 */
export const createAgentLogs = async (logs: AgentLogData[]) => {
  try {
    if (!('agentRunLog' in prisma)) {
      console.warn('AgentRunLog 模型不存在，可能需要重新生成 Prisma 客户端');
      return { count: 0 };
    }

    const result = await (prisma as any).agentRunLog.createMany({
      data: logs.map((log) => ({
        agentRunId: log.agentRunId,
        logLevel: log.logLevel || 'info',
        message: log.message,
        shouldDisplay: log.shouldDisplay !== undefined 
          ? log.shouldDisplay 
          : shouldDisplayLog(log.message),
        timestamp: log.timestamp || new Date(),
      })),
    });
    return result;
  } catch (error: any) {
    if (
      error?.code === 'P2001' || 
      error?.code === 'P2025' || 
      error?.code === 'P1001' ||
      error?.message?.includes('does not exist') ||
      error?.message?.includes('Unknown model')
    ) {
      return { count: 0 };
    }
    console.error('批量创建 Agent 运行日志失败:', error);
    throw error;
  }
};

/**
 * 获取指定 Agent Run 的所有日志
 */
export const getAgentRunLogs = async (
  agentRunId: number,
  options?: {
    limit?: number;
    offset?: number;
    logLevel?: string;
    orderBy?: 'asc' | 'desc';
  }
) => {
  try {
    if (!('agentRunLog' in prisma)) {
      return [];
    }

    const where: any = { agentRunId };
    
    if (options?.logLevel) {
      where.logLevel = options.logLevel;
    }

    const logs = await (prisma as any).agentRunLog.findMany({
      where,
      orderBy: {
        timestamp: options?.orderBy || 'asc',
      },
      take: options?.limit,
      skip: options?.offset,
    });

    return logs;
  } catch (error: any) {
    if (
      error?.code === 'P2001' || 
      error?.code === 'P2025' || 
      error?.code === 'P1001' ||
      error?.message?.includes('does not exist') ||
      error?.message?.includes('Unknown model')
    ) {
      return [];
    }
    console.error('获取 Agent 运行日志失败:', error);
    throw error;
  }
};

/**
 * 获取指定 Agent Run 的日志统计
 */
export const getAgentRunLogStats = async (agentRunId: number) => {
  try {
    if (!('agentRunLog' in prisma)) {
      return {
        total: 0,
        info: 0,
        warning: 0,
        error: 0,
        debug: 0,
      };
    }

    const logs = await (prisma as any).agentRunLog.findMany({
      where: { agentRunId },
      select: {
        logLevel: true,
      },
    });

    const stats = {
      total: logs.length,
      info: logs.filter((log: any) => log.logLevel === 'info').length,
      warning: logs.filter((log: any) => log.logLevel === 'warning').length,
      error: logs.filter((log: any) => log.logLevel === 'error').length,
      debug: logs.filter((log: any) => log.logLevel === 'debug').length,
    };

    return stats;
  } catch (error: any) {
    if (
      error?.code === 'P2001' || 
      error?.code === 'P2025' || 
      error?.code === 'P1001' ||
      error?.message?.includes('does not exist') ||
      error?.message?.includes('Unknown model')
    ) {
      return {
        total: 0,
        info: 0,
        warning: 0,
        error: 0,
        debug: 0,
      };
    }
    console.error('获取 Agent 运行日志统计失败:', error);
    throw error;
  }
};

/**
 * 从控制台输出中解析日志级别
 */
export const parseLogLevel = (message: string): 'info' | 'warning' | 'error' | 'debug' => {
  const lowerMessage = message.toLowerCase();
  
  if (lowerMessage.includes('error') || lowerMessage.includes('错误') || lowerMessage.includes('[错误]')) {
    return 'error';
  }
  if (lowerMessage.includes('warning') || lowerMessage.includes('警告') || lowerMessage.includes('[警告]')) {
    return 'warning';
  }
  if (lowerMessage.includes('debug') || lowerMessage.includes('调试') || lowerMessage.includes('[调试]')) {
    return 'debug';
  }
  
  return 'info';
};

/**
 * 检查消息是否应该显示（满足 {agentName}.agent 格式）
 * 支持的格式：FredEngine.agent, NtyEngine.agent, QueryEngine.agent 等
 */
export const shouldDisplayLog = (message: string): boolean => {
  // 匹配 {agentName}Engine.agent 格式，不区分大小写
  // 例如：FredEngine.agent, fredengine.agent, FREDENGINE.agent
  const pattern = /[a-zA-Z]+Engine\.agent/i;
  return pattern.test(message);
};

