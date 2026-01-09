import { Request, Response } from 'express';
import prisma from '../db/client';
import {
  OpportunityListItem,
  OpportunityRunItem,
  OpportunityRunDetail,
} from '../types';

// 获取机会列表
export const getOpportunities = async (
  req: Request,
  res: Response<OpportunityListItem[] | { error: string }>
) => {
  try {
    const opportunities = await prisma.opportunity.findMany({
      orderBy: { updatedAt: 'desc' },
      select: {
        id: true,
        polymarketId: true,
        title: true,
        possibleResults: true,
        lastRunTime: true,
        confidence: true,
        lastSelectedOption: true,
        runStatus: true,
        lastRunNewsCount: true,
        lastRunDataSource: true,
      },
    });

    // 处理 SQLite 的 JSON 字符串格式（如果是 SQLite）
    const processedOpportunities = opportunities.map((opp: any) => {
      let possibleResults: string[] = [];
      
      if (Array.isArray(opp.possibleResults)) {
        // PostgreSQL 直接返回数组
        possibleResults = opp.possibleResults;
      } else if (typeof opp.possibleResults === 'string') {
        // SQLite 返回 JSON 字符串，需要解析
        try {
          possibleResults = JSON.parse(opp.possibleResults);
        } catch (e) {
          // 如果解析失败，使用默认值
          possibleResults = ['是', '否'];
        }
      } else {
        // 默认值
        possibleResults = ['是', '否'];
      }

      return {
        ...opp,
        possibleResults,
      };
    });

    res.json(processedOpportunities);
  } catch (error) {
    console.error('获取机会列表错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

// 获取一个机会的运行列表（倒序排序）
export const getOpportunityRuns = async (
  req: Request<{ id: string }>,
  res: Response<OpportunityRunItem[] | { error: string }>
) => {
  try {
    const opportunityId = parseInt(req.params.id);

    if (isNaN(opportunityId)) {
      return res.status(400).json({ error: '无效的机会ID' });
    }
    console.log('opportunityId', opportunityId)
    const runs = await prisma.opportunityRun.findMany({
      where: { opportunityId },
      orderBy: { runTime: 'desc' },
    });

    res.json(runs);
  } catch (error) {
    console.error('获取机会运行列表错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

// 获取机会运行详情
export const getOpportunityRunDetail = async (
  req: Request<{ runId: string }>,
  res: Response<OpportunityRunDetail | { error: string }>
) => {
  try {
    const runId = parseInt(req.params.runId);

    if (isNaN(runId)) {
      return res.status(400).json({ error: '无效的运行ID' });
    }

    const run = await prisma.opportunityRun.findUnique({
      where: { id: runId },
      include: {
        agentRuns: {
          select: {
            id: true,
            source: true,
            runStatus: true,
            newsCount: true,
            dataSource: true,
            report: true,
            streamlitUrl: true,
          },
        },
      },
    });

    if (!run) {
      return res.status(404).json({ error: '运行记录不存在' });
    }

    res.json({
      id: run.id,
      runTime: run.runTime,
      confidence: run.confidence,
      selectedOption: run.selectedOption,
      runStatus: run.runStatus,
      newsCount: run.newsCount,
      dataSource: run.dataSource,
      report: run.report,
      agentRuns: run.agentRuns,
    });
  } catch (error) {
    console.error('获取机会运行详情错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

// 更新运行记录的报告（用于 ReportEngine 合并报告后更新）
export const updateRunReport = async (
  req: Request<{ runId: string }, {}, { report: string }>,
  res: Response<{ success: boolean } | { error: string }>
) => {
  try {
    const runId = parseInt(req.params.runId);
    const { report } = req.body;

    if (isNaN(runId)) {
      return res.status(400).json({ error: '无效的运行ID' });
    }

    if (!report) {
      return res.status(400).json({ error: '报告内容不能为空' });
    }

    await prisma.opportunityRun.update({
      where: { id: runId },
      data: {
        report,
      },
    });

    res.json({ success: true });
  } catch (error) {
    console.error('更新运行记录报告错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

