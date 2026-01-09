import cron from 'node-cron';
import prisma from '../db/client';
import { executePrediction } from './prediction.service';

/**
 * 定时任务服务
 * 定时执行机会预测
 */
class SchedulerService {
  private cronJob: cron.ScheduledTask | null = null;

  /**
   * 启动定时任务
   * @param cronExpression cron表达式，默认为每天凌晨2点执行
   */
  start(cronExpression: string = '0 2 * * *') {
    if (this.cronJob) {
      console.log('定时任务已在运行');
      return;
    }

    console.log(`启动定时任务，cron表达式: ${cronExpression}`);

    this.cronJob = cron.schedule(cronExpression, async () => {
      console.log('开始执行定时预测任务...');
      await this.runScheduledPredictions();
    });

    console.log('定时任务已启动');
  }

  /**
   * 停止定时任务
   */
  stop() {
    if (this.cronJob) {
      this.cronJob.stop();
      this.cronJob = null;
      console.log('定时任务已停止');
    }
  }

  /**
   * 执行定时预测
   * 获取需要预测的机会并执行（每次只运行一个，按更新时间排序选择最早的）
   */
  private async runScheduledPredictions() {
    try {
      // 获取状态为idle或completed的机会，按更新时间升序排序，只取最早的一个
      const opportunity = await prisma.opportunity.findFirst({
        where: {
          runStatus: {
            in: ['idle', 'completed'],
          },
        },
        orderBy: {
          updatedAt: 'asc', // 按更新时间升序，选择最早更新的
        },
      });

      if (!opportunity) {
        console.log('没有找到需要预测的机会');
        return;
      }

      console.log(`找到需要预测的机会: ${opportunity.id} (${opportunity.title})`);
      console.log(`更新时间: ${opportunity.updatedAt.toISOString()}`);

      try {
        console.log(`开始预测机会: ${opportunity.id} (${opportunity.title})`);

        await executePrediction(opportunity.id);
        console.log(`机会 ${opportunity.id} 预测完成`);
      } catch (error) {
        console.error(`预测机会 ${opportunity.id} 失败:`, error);
        // 预测失败时，更新状态为 failed，避免重复尝试
        try {
          await prisma.opportunity.update({
            where: { id: opportunity.id },
            data: { runStatus: 'failed' },
          });
        } catch (updateError) {
          console.error(`更新机会 ${opportunity.id} 状态失败:`, updateError);
        }
      }

      console.log('定时预测任务完成');
    } catch (error) {
      console.error('定时预测任务错误:', error);
    }
  }

  /**
   * 手动触发一次预测（用于测试）
   */
  async triggerManual() {
    await this.runScheduledPredictions();
  }

  /**
   * 启动时执行预测
   * 服务启动后自动执行一次预测任务
   */
  async runOnStartup() {
    console.log('服务启动，开始执行启动时预测任务...');
    try {
      await this.runScheduledPredictions();
      console.log('启动时预测任务完成');
    } catch (error) {
      console.error('启动时预测任务错误:', error);
      // 不抛出错误，避免影响服务启动
    }
  }
}

export const schedulerService = new SchedulerService();

