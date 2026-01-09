import prisma from '../db/client';
import { spawnPredictionScript, spawnMergeReportScript, DataSource } from './python.service';
import { socketService } from './socket.service';
import { optimizePredictionQuery, selectPredictionOption } from './ai.service';

/**
 * 处理从 stdout 解析的报告更新（替代 HTTP API 调用）
 * Python 脚本通过 stdout 输出 [REPORT_UPDATE]{...json...} 格式的消息
 */
async function handleReportUpdateFromStdout(
  reportData: {
    type: string;
    runId: number;
    report?: string;
    error?: string;
  }
) {
  try {
    const { runId, report, error } = reportData;

    if (error) {
      console.error(`[ReportEngine] 报告生成失败: ${error}`);
      // 更新运行状态为失败
      await prisma.opportunityRun.update({
        where: { id: runId },
        data: {
          runStatus: 'failed',
        },
      });
      return;
    }

    if (!report) {
      console.warn(`[ReportEngine] 报告数据为空，runId: ${runId}`);
      return;
    }

    // 更新运行记录的报告
    await prisma.opportunityRun.update({
      where: { id: runId },
      data: {
        report,
        runStatus: 'completed',
      },
    });

    // 发送状态更新到前端
    socketService.emitStatusUpdate({
      runId,
      status: 'completed',
      message: '报告合并完成',
    });

    socketService.emitConsoleOutput(
      'report',
      `报告已更新到运行记录 ${runId}`,
      runId
    );

    console.log(`[ReportEngine] 报告已更新到运行记录 ${runId}`);
  } catch (error) {
    console.error('处理 stdout 报告更新错误:', error);
    // 不抛出错误，避免影响主流程
  }
}

/**
 * 处理从 stdout 解析的状态更新（替代 HTTP API 调用）
 * Python 脚本通过 stdout 输出 [STATUS_UPDATE]{...json...} 格式的消息
 */
async function handleStatusUpdateFromStdout(
  statusData: {
    type: string;
    runId: number;
    agentRunId: number;
    status: string;
    streamlitUrl?: string;
    report?: string;
    newsCount?: number;
  },
  expectedAgentRunId: number
) {
  try {
    const { runId, agentRunId, status, streamlitUrl, report, newsCount } = statusData;

    // 验证 agentRunId 是否匹配（安全措施）
    if (agentRunId !== expectedAgentRunId) {
      console.warn(
        `状态更新的 agentRunId (${agentRunId}) 与期望的 (${expectedAgentRunId}) 不匹配，已忽略`
      );
      return;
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
    if (newsCount !== undefined) {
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
        (agent: { runStatus: string }) =>
          agent.runStatus === 'completed' || agent.runStatus === 'failed'
      );

      if (allCompleted) {
        // 合并所有agent的报告
        await mergeAgentReports(runId);
      }
    }
  } catch (error) {
    console.error('处理 stdout 状态更新错误:', error);
    // 不抛出错误，避免影响主流程
  }
}

// 四种不同的数据源 - 对应 poly-mas SingleEngineApp 中的 Agent
const DATA_SOURCES: DataSource[] = ['query', 'nty', 'fred', 'opportunity'];

/**
 * 执行机会预测
 * 1. 创建运行记录
 * 2. 为每个数据源创建agent运行记录
 * 3. 调用Python脚本执行预测
 * 4. 等待agent完成并合并报告
 */
export const executePrediction = async (opportunityId: number) => {
  try {
    // 获取机会信息
    const opportunity = await prisma.opportunity.findUnique({
      where: { id: opportunityId },
    });

    if (!opportunity) {
      throw new Error(`机会 ${opportunityId} 不存在`);
    }

    // 更新机会状态为运行中
    await prisma.opportunity.update({
      where: { id: opportunityId },
      data: {
        runStatus: 'running',
      },
    });
    console.log("opportunity", opportunity)

    // 创建运行记录
    const run = await prisma.opportunityRun.create({
      data: {
        opportunityId,
        runStatus: 'running',
        runTime: new Date(),
      },
    });

    // 为每个数据源创建agent运行记录
    const agentRuns = await Promise.all(
      DATA_SOURCES.map((source) =>
        prisma.opportunityAgentRun.create({
          data: {
            runId: run.id,
            source,
            runStatus: 'running',
          },
        })
      )
    );

    // 获取原始查询（使用机会标题或polymarketId）
    const originalQuery = opportunity.title || opportunity.polymarketId;

    // 处理 possibleResults（兼容 SQLite 和 PostgreSQL）

    let possibleResults: string[] = [];
    if (Array.isArray(opportunity.possibleResults)) {
      // PostgreSQL 直接返回数组
      possibleResults = opportunity.possibleResults;
    } else if (typeof opportunity.possibleResults === 'string') {
      // SQLite 返回 JSON 字符串，需要解析
      try {
        possibleResults = JSON.parse(opportunity.possibleResults);
      } catch (e) {
        // 如果解析失败，使用默认值
        possibleResults = ['是', '否'];
      }
    } else {
      // 默认值
      possibleResults = ['是', '否'];
    }

    // 使用 AI 服务优化查询
    console.log(`开始优化查询: "${originalQuery}"，可选结果: ${possibleResults.join('、')}`);
    const optimizationResult = await optimizePredictionQuery({
      originalQuery,
      possibleResults,
    });
    
    const query = optimizationResult.optimizedQuery;
    console.log("-------------optimizedQuery--------")
    console.log(`查询优化完成: "${originalQuery}" -> "${query}"`);
    if (optimizationResult.reasoning) {
      console.log(`优化说明: ${optimizationResult.reasoning}`);
    }

    // 发送开始预测的状态更新
    socketService.emitStatusUpdate({
      runId: run.id,
      status: 'running',
      message: `开始执行预测: ${query}`,
    });

    // 为每个数据源启动独立的Python进程，调用对应的 poly-mas Agent
    const processes = agentRuns.map((agentRun, index) => {
      const source = DATA_SOURCES[index];
      
      console.log(`启动 ${source} Agent (运行ID: ${run.id}, Agent运行ID: ${agentRun.id})`);
      
      // 发送Agent启动状态
      socketService.emitStatusUpdate({
        runId: run.id,
        agentRunId: agentRun.id,
        source,
        status: 'running',
        message: `${source} Agent 启动中...`,
      });
      
      socketService.emitConsoleOutput(
        source,
        `启动 ${source} Agent 进行预测...`,
        run.id,
        agentRun.id
      );

      // 启动Python脚本执行预测
      const pythonProcess = spawnPredictionScript(
        source,
        query,
        run.id,
        agentRun.id
      );

      // 处理Python脚本输出
      // 使用缓冲区处理可能被分割的消息（stdout 可能分多次接收）
      let stdoutBuffer = '';
      
      pythonProcess.stdout?.on('data', async (data) => {
        const output = data.toString();
        stdoutBuffer += output;
        
        // 按行分割处理（Python 的 print 会输出换行符）
        const lines = stdoutBuffer.split('\n');
        stdoutBuffer = lines.pop() || ''; // 保留最后一行（可能不完整）
        
        for (const line of lines) {
          if (!line.trim()) continue;
          
          console.log(`[${source}] Python输出: ${line}`);
          
          // 解析状态更新消息（格式: [STATUS_UPDATE]{...json...}）
          const statusUpdateMatch = line.match(/\[STATUS_UPDATE\](.+)/);
          if (statusUpdateMatch) {
            try {
              const statusData: {
                type: string;
                runId: number;
                agentRunId: number;
                status: string;
                streamlitUrl?: string;
                report?: string;
                newsCount?: number;
              } = JSON.parse(statusUpdateMatch[1]);
              
              if (statusData.type === 'status_update' && statusData.runId && statusData.agentRunId) {
                console.log(`[${source}] 解析到状态更新: ${statusData.status}, runId=${statusData.runId}, agentRunId=${statusData.agentRunId}`);
                // 更新数据库状态
                await handleStatusUpdateFromStdout(statusData, agentRun.id);
                // 不输出状态更新消息到控制台（避免重复）
                continue;
              }
            } catch (e) {
              console.error(`[${source}] 解析状态更新失败:`, e, '原始消息:', line);
              // 如果解析失败，继续作为普通日志输出
            }
          }
          
          // 转发控制台输出，包含 runId 和 agentRunId
          socketService.emitConsoleOutput(
            source,
            line.trim(),
            run.id,
            agentRun.id
          );
          
          // 尝试从输出中提取新闻消息（如果包含新闻信息）
          if (line.includes('新闻') || line.includes('news') || line.includes('找到')) {
            socketService.emitNewsMessage({
              source,
              news: line.trim(),
              runId: run.id,
              agentRunId: agentRun.id,
            });
          }
        }
        
        // 处理缓冲区中剩余的内容（如果包含完整的消息）
        if (stdoutBuffer.includes('[STATUS_UPDATE]')) {
          const statusUpdateMatch = stdoutBuffer.match(/\[STATUS_UPDATE\](.+?)(?:\n|$)/);
          if (statusUpdateMatch) {
            try {
              const statusData: {
                type: string;
                runId: number;
                agentRunId: number;
                status: string;
                streamlitUrl?: string;
                report?: string;
                newsCount?: number;
              } = JSON.parse(statusUpdateMatch[1]);
              
              if (statusData.type === 'status_update' && statusData.runId && statusData.agentRunId) {
                console.log(`[${source}] 解析到状态更新（缓冲区）: ${statusData.status}`);
                await handleStatusUpdateFromStdout(statusData, agentRun.id);
                stdoutBuffer = stdoutBuffer.replace(/\[STATUS_UPDATE\].+?(?:\n|$)/, '');
                return;
              }
            } catch (e) {
              // JSON 可能不完整，等待更多数据
            }
          }
        }
      });

      pythonProcess.stderr?.on('data', (data) => {
        const error = data.toString();
        console.error(`[${source}]: ${error}`);
        
        // 转发错误输出，包含 runId 和 agentRunId
        socketService.emitConsoleOutput(
          source,
          `${error.trim()}`,
          run.id,
          agentRun.id
        );
      });

      pythonProcess.on('close', async (code) => {
        // 注意：状态更新应该已经通过 stdout 的 [STATUS_UPDATE] 消息处理了
        // 这里只处理进程退出但未收到状态更新的情况（作为兜底）
        
        // 检查数据库中当前状态
        const currentAgentRun = await prisma.opportunityAgentRun.findUnique({
          where: { id: agentRun.id },
        });
        
        // 如果状态还是 'running'，说明可能没有收到 stdout 的状态更新
        if (currentAgentRun?.runStatus === 'running') {
          if (code === 0) {
            console.log(`[${source}] Agent进程退出（退出码: ${code}），但未收到状态更新，手动更新为完成`);
            // 手动更新状态（兜底逻辑）
            await handleStatusUpdateFromStdout(
              {
                type: 'status_update',
                runId: run.id,
                agentRunId: agentRun.id,
                status: 'completed',
              },
              agentRun.id
            );
          } else {
            console.error(`[${source}] Agent进程退出失败（退出码: ${code}），但未收到状态更新，手动更新为失败`);
            // 手动更新状态（兜底逻辑）
            await handleStatusUpdateFromStdout(
              {
                type: 'status_update',
                runId: run.id,
                agentRunId: agentRun.id,
                status: 'failed',
                report: `进程退出码: ${code}`,
              },
              agentRun.id
            );
          }
        } else {
          // 状态已经更新过了，只记录日志
          console.log(`[${source}] Agent进程退出（退出码: ${code}），状态已更新: ${currentAgentRun?.runStatus}`);
        }
      });

      pythonProcess.on('error', (error) => {
        console.error(`[${source}] 进程启动错误:`, error);
        
        // 发送错误状态
        socketService.emitStatusUpdate({
          runId: run.id,
          agentRunId: agentRun.id,
          source,
          status: 'failed',
          message: `${source} Agent 启动失败: ${error.message}`,
        });
        
        socketService.emitConsoleOutput(
          source,
          `[错误] 进程启动失败: ${error.message}`,
          run.id,
          agentRun.id
        );
      });

      return {
        source,
        agentRunId: agentRun.id,
        process: pythonProcess,
      };
    });

    return {
      runId: run.id,
      agentRunIds: agentRuns.map((ar) => ar.id),
      processes,
    };
  } catch (error) {
    console.error('执行预测错误:', error);
    throw error;
  }
};

/**
 * 合并agent运行报告
 * 当所有agent都完成后，合并它们的报告
 */
export const mergeAgentReports = async (runId: number) => {
  try {
    const run = await prisma.opportunityRun.findUnique({
      where: { id: runId },
      include: {
        agentRuns: true,
      },
    });

    if (!run) {
      throw new Error(`运行记录 ${runId} 不存在`);
    }

    // 检查是否所有agent都已完成
    const allCompleted = run.agentRuns.every(
      (agent: { runStatus: string }) => agent.runStatus === 'completed' || agent.runStatus === 'failed'
    );

    if (!allCompleted) {
      console.log('还有agent未完成，等待中...');
      return;
    }

    // 获取机会信息，用于构建查询
    const opportunity = await prisma.opportunity.findUnique({
      where: { id: run.opportunityId },
    });
    const query = opportunity?.title || opportunity?.polymarketId || '机会预测报告';

    // 准备报告数据（按顺序：query, fred, nty）
    const reportData = run.agentRuns
      .filter((agent: { report: string | null }) => agent.report)
      .map((agent: { source: string; report: string | null }) => ({
        source: agent.source,
        content: agent.report || '',
      }));

    // 计算统计数据
    const totalNewsCount = run.agentRuns.reduce(
      (sum: number, agent: { newsCount: number | null }) => sum + (agent.newsCount || 0),
      0
    );

    const confidences = run.agentRuns
      .map((agent: { runStatus: string; confidence: number | null }) => agent.runStatus === 'completed' && agent.confidence)
      .filter((c: boolean | number | null): c is number => c !== null && c !== false && typeof c === 'number');
    const avgConfidence =
      confidences.length > 0
        ? confidences.reduce((sum: number, c: number) => sum + c, 0) / confidences.length
        : null;

    // 调用 ReportEngine 生成合并报告
    console.log(`[ReportEngine] 开始生成合并报告 (运行ID: ${runId})`);
    
    socketService.emitStatusUpdate({
      runId,
      status: 'running',
      message: '开始合并报告...',
    });
    
    socketService.emitConsoleOutput('report', '开始生成合并报告...', runId);
    
    let mergedReport = '';
    
    try {
      const mergeProcess = spawnMergeReportScript(
        runId,
        query,
        reportData,
        '' // forum_logs 暂时为空
      );

      // 处理输出
      let hasError = false;
      let errorMessage = '';
      
      // 使用缓冲区处理可能被分割的报告更新消息
      let reportBuffer = '';
      let inReportUpdate = false; // 标记是否正在接收报告更新消息

      mergeProcess.stdout?.on('data', async (data) => {
        const output = data.toString();
        
        // 检查是否包含 [REPORT_UPDATE] 标记
        if (output.includes('[REPORT_UPDATE]')) {
          // 如果缓冲区中已经有其他内容，先处理之前的普通日志
          if (!inReportUpdate && reportBuffer.trim()) {
            console.log(`[ReportEngine] 输出: ${reportBuffer}`);
            socketService.emitConsoleOutput('report', reportBuffer.trim(), runId);
            reportBuffer = '';
          }
          
          inReportUpdate = true;
          
          // 按行分割处理（可能包含 [REPORT_UPDATE] 标记）
          const lines = output.split('\n');
          let foundUpdate = false;
          
          for (let i = 0; i < lines.length; i++) {
            const line = lines[i];
            
            if (line.includes('[REPORT_UPDATE]')) {
              foundUpdate = true;
              // 提取 [REPORT_UPDATE] 之后的内容
              const startIndex = line.indexOf('[REPORT_UPDATE]') + '[REPORT_UPDATE]'.length;
              const jsonStart = line.substring(startIndex);
              
              // 如果这一行还有 JSON 内容，添加到缓冲区
              if (jsonStart.trim()) {
                reportBuffer += jsonStart;
              }
              
              // 后续行都是 JSON 的一部分
              if (i < lines.length - 1) {
                reportBuffer += '\n' + lines.slice(i + 1).join('\n');
              }
              break;
            } else if (!foundUpdate) {
              // [REPORT_UPDATE] 之前的行是普通日志
              if (line.trim()) {
                console.log(`[ReportEngine] 输出: ${line}`);
                socketService.emitConsoleOutput('report', line.trim(), runId);
              }
            }
          }
        } else if (inReportUpdate) {
          // 继续累积报告数据（JSON 的一部分）
          reportBuffer += output;
        } else {
          // 普通日志输出
          console.log(`[ReportEngine] 输出: ${output}`);
          socketService.emitConsoleOutput('report', output.trim(), runId);
        }
        
        // 尝试解析完整的 JSON
        if (inReportUpdate && reportBuffer.trim()) {
          // 清理数据：移除 markdown 代码块标记（如果有）
          let cleanedBuffer = reportBuffer
            .replace(/```json/g, '')
            .replace(/```/g, '')
            .trim();
          
          try {
            // 第一次尝试：直接解析 JSON
            const reportData = JSON.parse(cleanedBuffer);
            
            if (reportData.type === 'report_update' && reportData.runId) {
              console.log(`[ReportEngine] 解析到报告更新，runId=${reportData.runId}, 报告长度=${reportData.report?.length || 0}`);
              
              // 更新数据库报告
              await handleReportUpdateFromStdout(reportData);
              
              // 重置缓冲区
              reportBuffer = '';
              inReportUpdate = false;
              
              // 不输出报告更新消息到控制台（避免重复）
              return;
            }
          } catch (parseError) {
            // JSON 可能还未完整，检查错误类型
            if (parseError instanceof SyntaxError) {
              const errorMessage = parseError.message || '';
              
              // 如果是 "Unterminated string" 或其他不完整错误，继续等待
              if (errorMessage.includes('Unterminated string') || 
                  errorMessage.includes('Unexpected end of JSON') ||
                  errorMessage.includes('Unexpected token')) {
                // JSON 还未完整，继续等待更多数据
                return;
              }
              
              // 如果是其他语法错误，尝试修复后重新解析
              console.warn(`[ReportEngine] JSON 解析失败，尝试修复: ${errorMessage}`);
              
              // 尝试修复常见问题
              let fixedBuffer = cleanedBuffer
                .replace(/\r/g, '')      // 移除回车符
                .replace(/\t/g, ' ');    // 将制表符替换为空格
              
              // 注意：不要移除 \n 和 \"，这些是 JSON 字符串中的有效转义字符
              
              try {
                // 第二次尝试：修复后解析
                const reportData = JSON.parse(fixedBuffer);
                
                if (reportData.type === 'report_update' && reportData.runId) {
                  console.log(`[ReportEngine] 修复后解析成功，runId=${reportData.runId}, 报告长度=${reportData.report?.length || 0}`);
                  
                  // 更新数据库报告
                  await handleReportUpdateFromStdout(reportData);
                  
                  // 重置缓冲区
                  reportBuffer = '';
                  inReportUpdate = false;
                  
                  return;
                }
              } catch (secondError) {
                // 修复后仍然失败，记录详细错误信息
                const secondErrorMessage = secondError instanceof SyntaxError ? secondError.message : String(secondError);
                const secondErrorPosMatch = secondErrorMessage.match(/position (\d+)/);
                const secondErrorPos = secondErrorPosMatch ? parseInt(secondErrorPosMatch[1]) : -1;
                
                console.error(`[ReportEngine] 修复后仍然失败: ${secondErrorMessage}`);
                
                // 显示错误位置附近的内容（如果知道错误位置）
                if (secondErrorPos >= 0 && secondErrorPos < fixedBuffer.length) {
                  const start = Math.max(0, secondErrorPos - 100);
                  const end = Math.min(fixedBuffer.length, secondErrorPos + 100);
                  console.error(`[ReportEngine] 错误位置附近的内容 (位置 ${secondErrorPos}):`);
                  console.error(fixedBuffer.substring(start, end));
                  console.error(' '.repeat(Math.min(100, secondErrorPos - start)) + '^');
                } else {
                  // 如果不知道错误位置，显示缓冲区的前后内容
                  console.error(`[ReportEngine] 缓冲区长度: ${reportBuffer.length}`);
                  console.error(`[ReportEngine] 前200字符: ${reportBuffer.substring(0, 200)}`);
                  console.error(`[ReportEngine] 后200字符: ${reportBuffer.substring(Math.max(0, reportBuffer.length - 200))}`);
                }
                
                // 如果解析失败，尝试查找下一个 [REPORT_UPDATE] 标记重新开始
                const nextIndex = reportBuffer.indexOf('[REPORT_UPDATE]', 1); // 从位置1开始查找，避免找到当前标记
                if (nextIndex >= 0) {
                  console.warn(`[ReportEngine] 发现新的 [REPORT_UPDATE] 标记，重新开始解析`);
                  reportBuffer = reportBuffer.substring(nextIndex + '[REPORT_UPDATE]'.length);
                  inReportUpdate = true;
                } else {
                  // 如果没有找到新的标记，继续等待（可能 JSON 还未完整）
                  // 不要清空缓冲区，等待更多数据
                }
              }
            } else {
              // 非 SyntaxError，直接记录
              console.error(`[ReportEngine] 解析报告更新失败:`, parseError);
            }
          }
        }
      });

      mergeProcess.stderr?.on('data', (data) => {
        const error = data.toString();
        console.error(`[ReportEngine] 错误: ${error}`);
        socketService.emitConsoleOutput('report', `[错误] ${error.trim()}`, runId);
        errorMessage += error;
      });

      // 等待进程完成
      await new Promise<void>((resolve, reject) => {
        mergeProcess.on('close', async (code) => {
          // 进程关闭时，检查是否有未处理的报告更新（缓冲区中可能还有数据）
          if (inReportUpdate && reportBuffer.trim()) {
            try {
              console.log(`[ReportEngine] 进程关闭时尝试解析缓冲区数据，长度: ${reportBuffer.length}`);
              
              // 清理数据
              let cleanedBuffer = reportBuffer
                .replace(/```json/g, '')
                .replace(/```/g, '')
                .replace(/\r/g, '')
                .replace(/\t/g, ' ')
                .trim();
              
              // 尝试解析
              let reportData;
              try {
                reportData = JSON.parse(cleanedBuffer);
              } catch (parseError) {
                // 如果直接解析失败，记录错误
                const errorMessage = parseError instanceof SyntaxError ? parseError.message : String(parseError);
                const errorPosMatch = errorMessage.match(/position (\d+)/);
                const errorPos = errorPosMatch ? parseInt(errorPosMatch[1]) : -1;
                
                console.error(`[ReportEngine] 进程关闭时解析报告更新失败: ${errorMessage}`);
                
                if (errorPos >= 0 && errorPos < cleanedBuffer.length) {
                  const start = Math.max(0, errorPos - 100);
                  const end = Math.min(cleanedBuffer.length, errorPos + 100);
                  console.error(`[ReportEngine] 错误位置附近的内容 (位置 ${errorPos}):`);
                  console.error(cleanedBuffer.substring(start, end));
                } else {
                  console.error(`[ReportEngine] 缓冲区长度: ${reportBuffer.length}, 前200字符: ${reportBuffer.substring(0, 200)}`);
                }
                throw parseError;
              }
              
              if (reportData.type === 'report_update' && reportData.runId) {
                console.log(`[ReportEngine] 进程关闭时解析到报告更新，runId=${reportData.runId}, 报告长度=${reportData.report?.length || 0}`);
                await handleReportUpdateFromStdout(reportData);
              }
            } catch (e) {
              // 如果解析失败，可能数据不完整或格式错误
              // 错误信息已在上面记录
            }
          }
          
          if (code === 0) {
            // 检查数据库中报告是否已更新
            const currentRun = await prisma.opportunityRun.findUnique({
              where: { id: runId },
            });
            
            if (currentRun?.report) {
              console.log(`[ReportEngine] 合并报告生成完成，报告长度: ${currentRun.report.length}`);
              socketService.emitConsoleOutput('report', '合并报告生成完成', runId);
              socketService.emitStatusUpdate({
                runId,
                status: 'completed',
                message: '报告合并完成',
              });
              resolve();
            } else {
              console.warn(`[ReportEngine] 进程退出成功，但数据库中未找到报告`);
              // 即使没有报告，也标记为完成（可能在其他地方处理）
              socketService.emitStatusUpdate({
                runId,
                status: 'completed',
                message: '报告生成完成',
              });
              resolve();
            }
          } else {
            console.error(`[ReportEngine] 合并报告生成失败，退出码: ${code}`);
            socketService.emitConsoleOutput('report', `[错误] 合并报告生成失败，退出码: ${code}`, runId);
            socketService.emitStatusUpdate({
              runId,
              status: 'failed',
              message: `报告合并失败: ${errorMessage || '未知错误'}`,
            });
            hasError = true;
            reject(new Error(`ReportEngine 生成失败: ${errorMessage || '未知错误'}`));
          }
        });

        mergeProcess.on('error', (error) => {
          console.error(`[ReportEngine] 进程启动错误:`, error);
          socketService.emitConsoleOutput('report', `[错误] 进程启动失败: ${error.message}`, runId);
          socketService.emitStatusUpdate({
            runId,
            status: 'failed',
            message: `报告合并失败: ${error.message}`,
          });
          hasError = true;
          reject(error);
        });
      });

      // 如果 ReportEngine 生成成功，从数据库读取更新后的报告
      // 因为 merge_report.py 会通过 API 更新报告
      const updatedRun = await prisma.opportunityRun.findUnique({
        where: { id: runId },
      });

      mergedReport = updatedRun?.report || '';

      // 如果 ReportEngine 失败，使用简单的文本合并作为后备
      if (hasError || !mergedReport) {
        console.log('[ReportEngine] 使用简单文本合并作为后备方案');
        mergedReport = reportData
          .map((r: { source: string; content: string }) => `## ${r.source}\n\n${r.content}`)
          .join('\n\n---\n\n');
      }
    } catch (error) {
      console.error('[ReportEngine] 调用失败，使用简单文本合并:', error);
      // 使用简单的文本合并作为后备
      mergedReport = reportData
        .map((r: { source: string; content: string }) => `## ${r.source}\n\n${r.content}`)
        .join('\n\n---\n\n');
    }

    // 使用 AI 选择预测选项
    let aiSelectedOption: string | null = null;
    let aiConfidence: number | null = null;
    
    // 处理 possibleResults（兼容 SQLite 和 PostgreSQL）
    let possibleResults: string[] = ['是', '否']; // 默认值
    if (opportunity) {
      if (Array.isArray(opportunity.possibleResults)) {
        possibleResults = opportunity.possibleResults;
      } else if (typeof opportunity.possibleResults === 'string') {
        try {
          possibleResults = JSON.parse(opportunity.possibleResults);
        } catch (e) {
          possibleResults = ['是', '否'];
        }
      }
    }

    // 尝试使用 AI 选择选项（即使 opportunity 不存在，也尝试使用默认的 possibleResults）
    try {
      console.log(`开始使用 AI 选择预测选项: "${query}"，可选结果: ${possibleResults.join('、')}`);
      
      const selectionResult = await selectPredictionOption({
        originalQuery: query,
        possibleResults,
        mergedReport,
      });

      aiSelectedOption = selectionResult.selectedOption;
      aiConfidence = selectionResult.confidence;
      
      console.log(`AI 选择完成: 选项 "${aiSelectedOption}"，置信度: ${(aiConfidence * 100).toFixed(1)}%`);
      if (selectionResult.reasoning) {
        console.log(`选择理由: ${selectionResult.reasoning}`);
      }

      // 发送 AI 选择结果的状态更新
      socketService.emitStatusUpdate({
        runId,
        status: 'completed',
        message: `AI 选择: ${aiSelectedOption} (置信度: ${(aiConfidence * 100).toFixed(1)}%)`,
      });
    } catch (error) {
      console.error('AI 选择选项失败:', error);
      // 如果 AI 选择失败，使用默认选项（第一个选项）
      aiSelectedOption = possibleResults[0] || '是';
      // 继续使用平均置信度
    }

    // 更新运行记录（优先使用 AI 选择的置信度，否则使用平均置信度）
    await prisma.opportunityRun.update({
      where: { id: runId },
      data: {
        runStatus: 'completed',
        report: mergedReport,
        newsCount: totalNewsCount,
        confidence: aiConfidence !== null ? aiConfidence : avgConfidence,
        selectedOption: aiSelectedOption, // 保存 AI 选择的选项
      },
    });

    // 更新机会的最后运行信息（优先使用 AI 选择的置信度）
    await prisma.opportunity.update({
      where: { id: run.opportunityId },
      data: {
        lastRunTime: run.runTime,
        confidence: aiConfidence !== null ? aiConfidence : avgConfidence,
        lastSelectedOption: aiSelectedOption, // 保存 AI 选择的选项
        runStatus: 'completed',
        lastRunNewsCount: totalNewsCount,
        lastRunDataSource: run.agentRuns.map((a: { source: string }) => a.source).join(', '),
      },
    });

    console.log(`运行记录 ${runId} 报告合并完成`);
    
    // 发送最终完成状态
    socketService.emitStatusUpdate({
      runId,
      status: 'completed',
      message: '预测任务全部完成',
    });
  } catch (error) {
    console.error('合并报告错误:', error);
    socketService.emitStatusUpdate({
      runId,
      status: 'failed',
      message: `合并报告错误: ${error instanceof Error ? error.message : '未知错误'}`,
    });
    throw error;
  }
};
