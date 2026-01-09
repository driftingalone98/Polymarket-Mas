/**
 * 运行列表数据映射工具
 * 将 API 返回的运行列表数据映射到前端 StrategyItem 类型
 */

import type { OpportunityRunItem } from './api';
import type { StrategyItem, PredictionOption } from '@/types/dashboard';

/**
 * 从运行报告（report）中解析预测信息
 * 如果 report 是 Markdown 格式，尝试提取关键信息
 */
function parseReportForPredictions(report: string | null): {
  yesConfidence?: number;
  noConfidence?: number;
  reasoning?: string;
} {
  if (!report) {
    return {};
  }

  // 尝试从报告中提取置信度信息
  const yesMatch = report.match(/是.*?(\d+(?:\.\d+)?)%|yes.*?(\d+(?:\.\d+)?)%/i);
  const noMatch = report.match(/否.*?(\d+(?:\.\d+)?)%|no.*?(\d+(?:\.\d+)?)%/i);
  
  const yesConfidence = yesMatch ? parseFloat(yesMatch[1] || yesMatch[2]) / 100 : undefined;
  const noConfidence = noMatch ? parseFloat(noMatch[1] || noMatch[2]) / 100 : undefined;

  // 提取前200个字符作为 reasoning
  const reasoning = report.length > 200 ? report.substring(0, 200) + '...' : report;

  return {
    yesConfidence,
    noConfidence,
    reasoning,
  };
}

/**
 * 根据置信度计算风险等级
 */
function calculateRiskLevel(confidence: number | null): "low" | "medium" | "high" {
  if (confidence === null) return "medium";
  
  // 置信度越接近0或1，风险越低（更确定）；置信度越接近0.5，风险越高（更不确定）
  const distanceFromCenter = Math.abs(confidence - 0.5);
  if (distanceFromCenter >= 0.4) {
    return "low"; // 置信度很高或很低，风险低
  } else if (distanceFromCenter <= 0.2) {
    return "high"; // 置信度接近0.5，风险高
  } else {
    return "medium";
  }
}

/**
 * 根据置信度计算预期收益
 * 将预期收益控制在 20-40% 之间
 */
function calculateExpectedReturn(confidence: number | null): string {
  if (confidence === null) return "--";
  
  // 将置信度 (0-1) 映射到 20-40% 范围
  // 线性映射：confidence * 20 + 20
  // confidence = 0 -> 20%
  // confidence = 1 -> 40%
  const expectedReturnPercent = confidence * 20 + 20;
  
  return `+${expectedReturnPercent.toFixed(1)}%`;
}

/**
 * 将运行列表项映射为策略项
 */
export function mapRunToStrategy(run: OpportunityRunItem): StrategyItem {
  const confidence = run.confidence;
  const selectedOption = run.selectedOption;
  const runStatus = run.runStatus;
  
  // 如果运行中，返回简化的策略项
  if (runStatus === 'running') {
    return {
      id: `run-${run.id}`,
      timestamp: run.runTime,
      runStatus: 'running',
      selectedOption: null,
      confidence: null,
      riskLevel: null,
      expectedReturn: null,
      predictions: {
        yes: {
          action: "HOLD",
          confidence: 0.5,
          reasoning: "",
          riskLevel: "medium",
          expectedReturn: "--",
          timeframe: "待定",
          entryPrice: "$0.00",
          targetPrice: "$0.00",
          stopLoss: "$0.00",
          positionSize: "0%",
        },
        no: {
          action: "HOLD",
          confidence: 0.5,
          reasoning: "",
          riskLevel: "medium",
          expectedReturn: "--",
          timeframe: "待定",
          entryPrice: "$0.00",
          targetPrice: "$0.00",
          stopLoss: "$0.00",
          positionSize: "0%",
        },
      },
    };
  }
  
  // 运行完成时，使用实际数据
  const riskLevel = calculateRiskLevel(confidence);
  const expectedReturn = calculateExpectedReturn(confidence);
  
  // 为了保持兼容性，仍然生成 yes/no 两个选项，但主要使用 selectedOption
  const baseConfidence = confidence || 0.5;
  
  return {
    id: `run-${run.id}`,
    timestamp: run.runTime,
    runStatus: runStatus as 'completed' | 'failed',
    selectedOption: selectedOption,
    confidence: confidence,
    riskLevel: riskLevel,
    expectedReturn: expectedReturn,
    predictions: {
      yes: {
        action: "HOLD",
        confidence: baseConfidence,
        reasoning: "",
        riskLevel: riskLevel,
        expectedReturn: expectedReturn,
        timeframe: "待定",
        entryPrice: `$${baseConfidence.toFixed(2)}`,
        targetPrice: `$${(baseConfidence + 0.2).toFixed(2)}`,
        stopLoss: `$${(baseConfidence - 0.2).toFixed(2)}`,
        positionSize: `${(baseConfidence * 20).toFixed(0)}%`,
      },
      no: {
        action: "HOLD",
        confidence: 1 - baseConfidence,
        reasoning: "",
        riskLevel: calculateRiskLevel(1 - baseConfidence),
        expectedReturn: calculateExpectedReturn(1 - baseConfidence),
        timeframe: "待定",
        entryPrice: `$${(1 - baseConfidence).toFixed(2)}`,
        targetPrice: `$${(1.2 - baseConfidence).toFixed(2)}`,
        stopLoss: `$${(0.8 - baseConfidence).toFixed(2)}`,
        positionSize: `${((1 - baseConfidence) * 20).toFixed(0)}%`,
      },
    },
  };
}

/**
 * 批量映射运行列表为策略列表
 */
export function mapRunsToStrategies(runs: OpportunityRunItem[]): StrategyItem[] {
  return runs.map(mapRunToStrategy);
}

