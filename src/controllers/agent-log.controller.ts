import { Request, Response } from 'express';
import prisma from '../db/client';
import {
  createAgentLog,
  createAgentLogs,
  getAgentRunLogs,
  getAgentRunLogStats,
  parseLogLevel,
} from '../services/agent-log.service';

/**
 * 创建 Agent 运行日志
 */
export const createLog = async (
  req: Request<{}, {}, { agentRunId: number; logLevel?: string; message: string }>,
  res: Response
) => {
  try {
    const { agentRunId, logLevel, message } = req.body;

    if (!agentRunId || !message) {
      return res.status(400).json({ error: 'agentRunId 和 message 不能为空' });
    }

    // 验证 agentRunId 是否存在
    const agentRun = await prisma.opportunityAgentRun.findUnique({
      where: { id: agentRunId },
    });

    if (!agentRun) {
      return res.status(404).json({ error: 'Agent 运行记录不存在' });
    }

    const log = await createAgentLog({
      agentRunId,
      logLevel: (logLevel as any) || parseLogLevel(message),
      message,
    });

    res.json({
      success: true,
      data: log,
    });
  } catch (error) {
    console.error('创建 Agent 运行日志错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

/**
 * 批量创建 Agent 运行日志
 */
export const createLogs = async (
  req: Request<{}, {}, { logs: Array<{ agentRunId: number; logLevel?: string; message: string }> }>,
  res: Response
) => {
  try {
    const { logs } = req.body;

    if (!logs || !Array.isArray(logs) || logs.length === 0) {
      return res.status(400).json({ error: 'logs 数组不能为空' });
    }

    const logData = logs.map((log) => ({
      agentRunId: log.agentRunId,
      logLevel: (log.logLevel as any) || parseLogLevel(log.message),
      message: log.message,
    }));

    const result = await createAgentLogs(logData);

    res.json({
      success: true,
      data: {
        count: result.count,
      },
    });
  } catch (error) {
    console.error('批量创建 Agent 运行日志错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

/**
 * 获取 Agent 运行日志列表
 */
export const getLogs = async (
  req: Request<{ agentRunId: string }>,
  res: Response
) => {
  try {
    const agentRunId = parseInt(req.params.agentRunId);

    if (isNaN(agentRunId)) {
      return res.status(400).json({ error: '无效的 agentRunId' });
    }

    const limit = req.query.limit ? parseInt(req.query.limit as string) : undefined;
    const offset = req.query.offset ? parseInt(req.query.offset as string) : undefined;
    const logLevel = req.query.logLevel as string | undefined;
    const orderBy = (req.query.orderBy as 'asc' | 'desc') || 'asc';
    const shouldDisplay = req.query.shouldDisplay === 'true' ? true : req.query.shouldDisplay === 'false' ? false : undefined;

    const logs = await getAgentRunLogs(agentRunId, {
      limit,
      offset,
      logLevel,
      orderBy,
      shouldDisplay: shouldDisplay ? 1 : 0,
    });

    res.json(logs);
  } catch (error) {
    console.error('获取 Agent 运行日志错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

/**
 * 获取 Agent 运行日志统计
 */
export const getLogStats = async (
  req: Request<{ agentRunId: string }>,
  res: Response
) => {
  try {
    const agentRunId = parseInt(req.params.agentRunId);

    if (isNaN(agentRunId)) {
      return res.status(400).json({ error: '无效的 agentRunId' });
    }

    const stats = await getAgentRunLogStats(agentRunId);

    res.json(stats);
  } catch (error) {
    console.error('获取 Agent 运行日志统计错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

