import { Router } from 'express';
import { login } from '../controllers/auth.controller';
import {
  getOpportunities,
  getOpportunityRuns,
  getOpportunityRunDetail,
  updateRunReport,
} from '../controllers/opportunity.controller';
import { startPrediction } from '../controllers/prediction.controller';
import { updateStreamlitStatus } from '../controllers/streamlit.controller';
import {
  getRunStatusHistory,
  getRunningPredictions,
} from '../controllers/realtime.controller';
import {
  createLog,
  createLogs,
  getLogs,
  getLogStats,
} from '../controllers/agent-log.controller';
import { authMiddleware } from '../middleware/auth';

const router = Router();

// 公开路由
router.post('/api/auth/login', login);

// 需要认证的路由
router.get('/api/opportunities', authMiddleware, getOpportunities);
router.get(
  '/api/opportunities/:id/runs',
  authMiddleware,
  getOpportunityRuns
);
router.get(
  '/api/opportunity-runs/:runId',
  authMiddleware,
  getOpportunityRunDetail
);
router.put(
  '/api/opportunity-runs/:runId/report',
  updateRunReport
);

// 预测任务接口
router.post('/api/opportunities/:id/predict', authMiddleware, startPrediction);

// Streamlit状态更新（可能需要单独的认证机制）
router.post('/api/streamlit/status', updateStreamlitStatus);

// 实时状态和历史消息接口
router.get('/api/realtime/runs/:runId/status', authMiddleware, getRunStatusHistory);
router.get('/api/realtime/running', authMiddleware, getRunningPredictions);

// Agent 运行日志接口
router.post('/api/agent-logs', createLog);
router.post('/api/agent-logs/batch', createLogs);
router.get('/api/agent-runs/:agentRunId/logs', authMiddleware, getLogs);
router.get('/api/agent-runs/:agentRunId/logs/stats', authMiddleware, getLogStats);

export default router;

