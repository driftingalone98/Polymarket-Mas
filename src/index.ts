import express from 'express';
import cors from 'cors';
import dotenv from 'dotenv';
import { createServer } from 'http';
import routes from './routes';
import { schedulerService } from './services/scheduler.service';
import { socketService } from './services/socket.service';
import prisma from './db/client';

// 加载环境变量
dotenv.config();

const app = express();
const server = createServer(app);
const PORT = process.env.PORT || 3000;

// 中间件
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// 请求日志中间件
app.use((req, res, next) => {
  console.log(`${new Date().toISOString()} - ${req.method} ${req.path}`);
  next();
});

// 路由
app.use(routes);

// 健康检查端点
app.get('/health', (req, res) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// 错误处理中间件
app.use(
  (
    err: Error,
    req: express.Request,
    res: express.Response,
    next: express.NextFunction
  ) => {
    console.error('未处理的错误:', err);
    res.status(500).json({
      error: '服务器内部错误',
      message: process.env.NODE_ENV === 'development' ? err.message : undefined,
    });
  }
);

// 404处理
app.use((req, res) => {
  res.status(404).json({ error: '路由不存在' });
});

// 初始化 Socket.IO
socketService.initialize(server);

// 启动服务器
server.listen(PORT, async () => {
  console.log(`服务器运行在端口 ${PORT}`);

  // 连接数据库
  try {
    await prisma.$connect();
    console.log('数据库连接成功');
  } catch (error) {
    console.error('数据库连接失败:', error);
    process.exit(1);
  }

  // 启动定时任务
  //每五个小时执行一次
  const cronExpression = process.env.CRON_EXPRESSION || '0 */5 * * *'; // 默认每五个小时执行一次
  schedulerService.start(cronExpression);

  // 启动时执行预测（如果启用）
  const runOnStartup = process.env.RUN_PREDICTION_ON_STARTUP !== 'false'; // 默认启用
  if (runOnStartup) {
    // 延迟执行，确保服务完全启动
    setTimeout(async () => {
      await schedulerService.runOnStartup();
    }, 3000); // 3秒后执行
  } else {
    console.log('启动时预测已禁用（设置 RUN_PREDICTION_ON_STARTUP=false 可禁用）');
  }
});

// 优雅关闭
process.on('SIGTERM', async () => {
  console.log('收到SIGTERM信号，开始优雅关闭...');
  schedulerService.stop();
  await prisma.$disconnect();
  server.close(() => {
    console.log('服务器已关闭');
    process.exit(0);
  });
});

process.on('SIGINT', async () => {
  console.log('收到SIGINT信号，开始优雅关闭...');
  schedulerService.stop();
  await prisma.$disconnect();
  server.close(() => {
    console.log('服务器已关闭');
    process.exit(0);
  });
});

