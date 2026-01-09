#!/usr/bin/env ts-node
/**
 * 测试 mergeAgentReports 函数
 * 
 * 使用方法:
 *   ts-node src/scripts/test-merge-reports.ts <runId>
 * 
 * 示例:
 *   ts-node src/scripts/test-merge-reports.ts 1
 */

import { mergeAgentReports } from '../services/prediction.service';
import prisma from '../db/client';

async function main() {
  const runIdArg = process.argv[2];
  
  if (!runIdArg) {
    console.error('请提供 runId 参数');
    console.log('使用方法: ts-node src/scripts/test-merge-reports.ts <runId>');
    process.exit(1);
  }
  
  const runId = parseInt(runIdArg);
  
  if (isNaN(runId)) {
    console.error(`无效的 runId: ${runIdArg}`);
    process.exit(1);
  }
  
  console.log(`开始测试 mergeAgentReports，runId: ${runId}`);
  console.log('='.repeat(60));
  
  try {
    // 检查运行记录是否存在
    const run = await prisma.opportunityRun.findUnique({
      where: { id: runId },
      include: {
        agentRuns: true,
        opportunity: true,
      },
    });
    
    if (!run) {
      console.error(`运行记录 ${runId} 不存在`);
      process.exit(1);
    }
    
    console.log(`\n运行记录信息:`);
    console.log(`  - 运行ID: ${run.id}`);
    console.log(`  - 机会ID: ${run.opportunityId}`);
    console.log(`  - 查询: ${run.opportunity?.title || run.opportunity?.polymarketId || 'N/A'}`);
    console.log(`  - 当前状态: ${run.runStatus}`);
    console.log(`  - Agent 数量: ${run.agentRuns.length}`);
    
    console.log(`\nAgent 运行状态:`);
    run.agentRuns.forEach((agent: any) => {
      console.log(`  - ${agent.source}: ${agent.runStatus} (报告长度: ${agent.report?.length || 0}, 新闻数: ${agent.newsCount || 0})`);
    });
    
    // 检查是否所有 agent 都已完成
    const allCompleted = run.agentRuns.every(
      (agent: { runStatus: string }) => agent.runStatus === 'completed' || agent.runStatus === 'failed'
    );
    
    if (!allCompleted) {
      console.log(`\n⚠️  警告: 还有 agent 未完成，mergeAgentReports 可能会提前返回`);
      const incompleteAgents = run.agentRuns.filter(
        (agent: { runStatus: string }) => agent.runStatus !== 'completed' && agent.runStatus !== 'failed'
      );
      console.log(`  未完成的 agent: ${incompleteAgents.map((a: any) => a.source).join(', ')}`);
      console.log(`\n是否继续? (y/n)`);
      
      // 简单等待用户输入（实际使用时可能需要更复杂的输入处理）
      await new Promise(resolve => setTimeout(resolve, 2000));
    }
    
    console.log(`\n开始执行 mergeAgentReports...`);
    console.log('-'.repeat(60));
    
    // 执行合并
    await mergeAgentReports(runId);
    
    console.log('-'.repeat(60));
    console.log(`\n✅ mergeAgentReports 执行完成`);
    
    // 检查结果
    const updatedRun = await prisma.opportunityRun.findUnique({
      where: { id: runId },
      include: {
        opportunity: true,
      },
    });
    
    if (updatedRun) {
      console.log(`\n更新后的运行记录:`);
      console.log(`  - 状态: ${updatedRun.runStatus}`);
      console.log(`  - 报告长度: ${updatedRun.report?.length || 0}`);
      console.log(`  - 新闻总数: ${updatedRun.newsCount || 0}`);
      console.log(`  - 置信度: ${updatedRun.confidence ? (updatedRun.confidence * 100).toFixed(1) + '%' : 'N/A'}`);
      console.log(`  - 选择的选项: ${updatedRun.selectedOption || 'N/A'}`);
      
      if (updatedRun.opportunity) {
        console.log(`\n更新后的机会信息:`);
        console.log(`  - 最后运行时间: ${updatedRun.opportunity.lastRunTime}`);
        console.log(`  - 置信度: ${updatedRun.opportunity.confidence ? (updatedRun.opportunity.confidence * 100).toFixed(1) + '%' : 'N/A'}`);
        console.log(`  - 选择的选项: ${updatedRun.opportunity.lastSelectedOption || 'N/A'}`);
        console.log(`  - 新闻总数: ${updatedRun.opportunity.lastRunNewsCount || 0}`);
      }
    }
    
  } catch (error) {
    console.error('\n❌ 测试失败:', error);
    if (error instanceof Error) {
      console.error('错误堆栈:', error.stack);
    }
    process.exit(1);
  } finally {
    await prisma.$disconnect();
  }
}

main()
  .then(() => {
    console.log('\n测试完成');
    process.exit(0);
  })
  .catch((error) => {
    console.error('未处理的错误:', error);
    process.exit(1);
  });

