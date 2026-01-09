import { spawn } from 'child_process';
import { promisify } from 'util';
import { exec } from 'child_process';
import path from 'path';

const execAsync = promisify(exec);

export interface PythonScriptResult {
  success: boolean;
  output?: string;
  error?: string;
}

/**
 * 数据源类型 - 对应 poly-mas SingleEngineApp 中的 Agent
 */
export type DataSource = 'fred' | 'nty' | 'query' | 'opportunity';

/**
 * 调用Python脚本执行机会预测（单个数据源）
 * @param source 数据源类型
 * @param query 预测查询
 * @param runId 运行记录ID
 * @param agentRunId Agent运行记录ID
 * @returns 执行结果
 */
export const runPredictionScript = async (
  source: DataSource,
  query: string,
  runId: number,
  agentRunId: number
): Promise<PythonScriptResult> => {
  try {
    const pythonScriptPath =
      process.env.PYTHON_SCRIPT_PATH || './scripts/predict.py';

    // 调用Python脚本，传递参数
    // 使用引号包裹query以防止特殊字符问题
    const command = `python3 "${pythonScriptPath}" --source ${source} --query "${query.replace(/"/g, '\\"')}" --run-id ${runId} --agent-run-id ${agentRunId}`;
    
    const { stdout, stderr } = await execAsync(command);

    return {
      success: true,
      output: stdout,
      error: stderr || undefined,
    };
  } catch (error: any) {
    console.error(`Python脚本执行错误 (${source}):`, error);
    return {
      success: false,
      error: error.message || 'Python脚本执行失败',
    };
  }
};

/**
 * 启动Python脚本作为子进程（用于长时间运行的任务）
 * 按数据源调用对应的 poly-mas SingleEngineApp Agent
 * @param source 数据源类型
 * @param query 预测查询
 * @param runId 运行记录ID
 * @param agentRunId Agent运行记录ID
 * @returns 子进程实例
 */
export const spawnPredictionScript = (
  source: DataSource,
  query: string,
  runId: number,
  agentRunId: number
) => {
  const pythonScriptPath =
    process.env.PYTHON_SCRIPT_PATH || './scripts/predict.py';

  const pythonProcess = spawn('python3', [
    pythonScriptPath,
    '--source',
    source,
    '--query',
    query,
    '--run-id',
    runId.toString(),
    '--agent-run-id',
    agentRunId.toString(),
  ], {
    stdio: ['pipe', 'pipe', 'pipe'],
  });

  return pythonProcess;
};

/**
 * 调用 Python 脚本合并报告（使用 ReportEngine）
 * @param runId 运行记录ID
 * @param query 查询内容
 * @param reports 报告数组（每个包含 source 和 content）
 * @param forumLogs 论坛日志（可选）
 * @returns 子进程实例
 */
export const spawnMergeReportScript = (
  runId: number,
  query: string,
  reports: Array<{ source: string; content: string }>,
  forumLogs: string = ''
) => {
  const mergeScriptPath =
    process.env.MERGE_SCRIPT_PATH || './scripts/merge_report.py';

  const pythonProcess = spawn('python3', [
    mergeScriptPath,
    '--run-id',
    runId.toString(),
    '--query',
    query,
    '--reports',
    JSON.stringify(reports),
    '--forum-logs',
    forumLogs,
  ], {
    stdio: ['pipe', 'pipe', 'pipe'],
  });

  return pythonProcess;
};

