import { Request, Response } from 'express';
import prisma from '../db/client';
import { executePrediction } from '../services/prediction.service';

/**
 * 启动某个机会的预测
 * 要求：当前不能有正在执行的预测
 */
export const startPrediction = async (
  req: Request<{ id: string }>,
  res: Response<
    | { success: boolean; message: string; runId?: number }
    | { error: string; message?: string; runningRunId?: number; runningOpportunityId?: number }
  >
) => {
  try {
    const opportunityId = parseInt(req.params.id);

    if (isNaN(opportunityId)) {
      return res.status(400).json({ error: '无效的机会ID' });
    }

    // 检查机会是否存在
    const opportunity = await prisma.opportunity.findUnique({
      where: { id: opportunityId },
    });

    if (!opportunity) {
      return res.status(404).json({ error: `机会 ${opportunityId} 不存在` });
    }

    // 检查该机会是否正在运行中
    if (opportunity.runStatus === 'running') {
      // 查找该机会的正在运行的记录
      const currentRun = await prisma.opportunityRun.findFirst({
        where: {
          opportunityId,
          runStatus: 'running',
        },
        orderBy: {
          runTime: 'desc',
        },
      });

      return res.status(409).json({
        error: '该机会的预测任务正在执行中',
        message: `机会 "${opportunity.title || opportunity.polymarketId}" 的预测任务正在执行中${currentRun ? `（运行ID: ${currentRun.id}）` : ''}，请等待完成后再启动新的预测`,
        runningRunId: currentRun?.id,
        runningOpportunityId: opportunity.id,
      });
    }


    // 启动预测（异步执行，不阻塞响应）
    executePrediction(opportunityId)
      .then((result) => {
        console.log(`预测任务启动成功: 机会 ${opportunityId}, 运行ID: ${result.runId}`);
      })
      .catch((error) => {
        console.error(`预测任务启动失败: 机会 ${opportunityId}`, error);
        // 更新机会状态为失败
        prisma.opportunity
          .update({
            where: { id: opportunityId },
            data: { runStatus: 'failed' },
          })
          .catch((updateError: unknown) => {
            console.error(`更新机会 ${opportunityId} 状态失败:`, updateError);
          });
      });

    // 立即返回响应（预测在后台执行）
    // 注意：由于预测是异步执行的，这里无法立即返回 runId
    // 如果需要 runId，可以通过 WebSocket 或轮询获取
    return res.json({
      success: true,
      message: `预测任务已启动，机会: ${opportunity.title || opportunity.polymarketId}`,
    });
  } catch (error) {
    console.error('启动预测错误:', error);
    return res.status(500).json({
      error: '服务器内部错误',
      message: error instanceof Error ? error.message : '未知错误',
    });
  }
};

