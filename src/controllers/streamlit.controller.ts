import { Request, Response } from 'express';
import prisma from '../db/client';
import { StreamlitStatusUpdate } from '../types';
import { mergeAgentReports } from '../services/prediction.service';
import { socketService } from '../services/socket.service';

// 接收streamlit的运行状态更新
export const updateStreamlitStatus = async (
  req: Request<{}, {}, StreamlitStatusUpdate>,
  res: Response<{ success: boolean } | { error: string }>
) => {
  try {
    const { runId, agentRunId, status, streamlitUrl, report, newsCount } = req.body;

    if (!runId || !agentRunId || !status) {
      return res.status(400).json({ error: '缺少必要参数' });
    }

    // 更新agent运行状态
    const updateData: {
      runStatus: string;
      streamlitUrl?: string;
      report?: string;
      newsCount?: number;
    } = {
      runStatus: status,
    };

    if (streamlitUrl) {
      updateData.streamlitUrl = streamlitUrl;
    }

    if (report) {
      updateData.report = report;
    }
    if (newsCount) {
      updateData.newsCount = newsCount;
    }
    await prisma.opportunityAgentRun.update({
      where: { id: agentRunId },
      data: updateData,
    });

    // 获取 agent 运行信息以获取 source
    const agentRun = await prisma.opportunityAgentRun.findUnique({
      where: { id: agentRunId },
    });

    // 发送状态更新到前端
    socketService.emitStatusUpdate({
      runId,
      agentRunId,
      source: agentRun?.source,
      status: status as 'running' | 'completed' | 'failed' | 'pending',
      message: `Agent ${status === 'completed' ? '完成' : status === 'failed' ? '失败' : '运行中'}`,
    });

    // 如果状态是完成或失败，发送控制台输出
    if (status === 'completed' || status === 'failed') {
      const source = agentRun?.source || 'unknown';
      socketService.emitConsoleOutput(
        source,
        `Agent ${status === 'completed' ? '预测完成' : '预测失败'}`,
        runId,
        agentRunId
      );
    }

    // 如果所有agent都完成了，更新运行状态
    if (status === 'completed' || status === 'failed') {
      const allAgentRuns = await prisma.opportunityAgentRun.findMany({
        where: { runId },
      });

      const allCompleted = allAgentRuns.every(
        (agent) =>
          agent.runStatus === 'completed' || agent.runStatus === 'failed'
      );

      if (allCompleted) {
        // 合并所有agent的报告
        await mergeAgentReports(runId);
      }
    }

    res.json({ success: true });
  } catch (error) {
    console.error('更新streamlit状态错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

