import { Request, Response } from 'express';
import prisma from '../db/client';

/**
 * 获取运行状态历史
 */
export const getRunStatusHistory = async (
  req: Request,
  res: Response
) => {
  try {
    const { runId } = req.params;

    if (!runId) {
      return res.status(400).json({ error: '缺少 runId 参数' });
    }

    const run = await prisma.opportunityRun.findUnique({
      where: { id: parseInt(runId) },
      include: {
        agentRuns: {
          orderBy: { createdAt: 'asc' },
        },
      },
    });

    if (!run) {
      return res.status(404).json({ error: '运行记录不存在' });
    }

    res.json({
      success: true,
      data: {
        runId: run.id,
        status: run.runStatus,
        runTime: run.runTime,
        agentRuns: run.agentRuns.map((agent) => ({
          id: agent.id,
          source: agent.source,
          status: agent.runStatus,
          streamlitUrl: agent.streamlitUrl,
          newsCount: agent.newsCount,
          confidence: agent.confidence,
          createdAt: agent.createdAt,
          updatedAt: agent.updatedAt,
        })),
      },
    });
  } catch (error) {
    console.error('获取运行状态历史错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

/**
 * 获取所有正在运行的预测任务
 */
export const getRunningPredictions = async (
  req: Request,
  res: Response
) => {
  try {
    const runningRuns = await prisma.opportunityRun.findMany({
      where: {
        runStatus: 'running',
      },
      include: {
        agentRuns: {
          where: {
            runStatus: 'running',
          },
        },
        opportunity: {
          select: {
            id: true,
            title: true,
            polymarketId: true,
          },
        },
      },
      orderBy: {
        runTime: 'desc',
      },
    });

    res.json({
      success: true,
      data: runningRuns.map((run) => ({
        runId: run.id,
        opportunityId: run.opportunityId,
        opportunity: run.opportunity,
        status: run.runStatus,
        runTime: run.runTime,
        agentRuns: run.agentRuns.map((agent) => ({
          id: agent.id,
          source: agent.source,
          status: agent.runStatus,
          streamlitUrl: agent.streamlitUrl,
        })),
      })),
    });
  } catch (error) {
    console.error('获取运行中预测错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

