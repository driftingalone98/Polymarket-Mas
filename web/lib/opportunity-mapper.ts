/**
 * 机会数据映射工具
 * 将 API 返回的机会数据映射到前端 Topic 类型
 */

import type { OpportunityListItem } from './api';
import type { Topic } from '@/types/dashboard';

/**
 * 将 API 返回的机会列表项映射为前端 Topic 类型
 */
export function mapOpportunityToTopic(opportunity: OpportunityListItem): Topic {
  // 映射运行状态
  const mapRunStatus = (status: string): Topic['status'] => {
    switch (status) {
      case 'running':
        return 'running';
      case 'completed':
        return 'completed';
      case 'failed':
        return 'error';
      case 'idle':
      default:
        return 'idle';
    }
  };

  // 计算进度（根据状态）
  const calculateProgress = (status: string): number => {
    switch (status) {
      case 'running':
        return 50; // 运行中默认50%
      case 'completed':
        return 100;
      case 'failed':
        return 0;
      default:
        return 0;
    }
  };

  // 计算数据收集状态
  const mapDataCollectionStatus = (status: string): Topic['dataCollectionStatus'] => {
    switch (status) {
      case 'running':
        return 'active';
      case 'completed':
        return 'completed';
      case 'failed':
        return 'error';
      default:
        return 'idle';
    }
  };

  // 计算数据源数量
  const calculateSourcesCount = (dataSource: string | null): number => {
    if (!dataSource) return 0;
    return dataSource.split(',').length;
  };

  // 生成预测文本（使用 lastSelectedOption，如果没有则使用置信度生成）
  const generatePrediction = (lastSelectedOption: string | null, confidence: number | null): string => {
    // 优先使用 lastSelectedOption
    if (lastSelectedOption) {
      return lastSelectedOption;
    }
    // 如果没有 lastSelectedOption，则根据置信度生成
    if (confidence === null) return '暂无预测';
    if (confidence >= 0.7) return '可能性高';
    if (confidence >= 0.5) return '可能性中等偏高';
    if (confidence >= 0.3) return '可能性中等偏低';
    return '可能性低';
  };

  const status = mapRunStatus(opportunity.runStatus);
  const lastUpdate = opportunity.lastRunTime || new Date().toISOString();

  return {
    id: opportunity.id.toString(),
    title: opportunity.title,
    status,
    progress: calculateProgress(opportunity.runStatus),
    dataCollectionStatus: mapDataCollectionStatus(opportunity.runStatus),
    newsCount: opportunity.lastRunNewsCount || 0,
    sourcesCount: calculateSourcesCount(opportunity.lastRunDataSource),
    lastUpdate,
    confidence: opportunity.confidence || 0,
    prediction: generatePrediction(opportunity.lastSelectedOption, opportunity.confidence),
    agents: [], // API 暂不返回 agent 信息
    strategies: [], // API 暂不返回策略信息
  };
}

/**
 * 批量映射机会列表
 */
export function mapOpportunitiesToTopics(opportunities: OpportunityListItem[]): Topic[] {
  return opportunities.map(mapOpportunityToTopic);
}

