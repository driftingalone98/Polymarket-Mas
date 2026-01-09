/**
 * 数据库初始化脚本
 * 用于创建初始用户和测试数据
 */

import prisma from '../db/client';
import { hashPassword } from '../utils/password';

async function initDatabase() {
  try {
    console.log('开始初始化数据库...');

    // 创建默认管理员用户
    const adminUsername = process.env.ADMIN_USERNAME || 'admin';
    const adminPassword = process.env.ADMIN_PASSWORD;
    
    if (!adminPassword) {
      throw new Error(
        'ADMIN_PASSWORD 环境变量未设置。请在 .env 文件中设置 ADMIN_PASSWORD，使用强密码。'
      );
    }
    
    if (adminPassword.length < 8) {
      throw new Error(
        'ADMIN_PASSWORD 密码长度至少需要 8 个字符。请设置更强的密码。'
      );
    }

    const existingUser = await prisma.user.findUnique({
      where: { username: adminUsername },
    });

    if (!existingUser) {
      const hashedPassword = await hashPassword(adminPassword);
      await prisma.user.create({
        data: {
          username: adminUsername,
          password: hashedPassword,
        },
      });
      console.log(`创建默认管理员用户: ${adminUsername}`);
    } else {
      console.log(`用户 ${adminUsername} 已存在`);
    }

    // // 创建示例机会（可选）
    // console.log(process.env.CREATE_SAMPLE_DATA);
    // const createSampleOpportunities = process.env.CREATE_SAMPLE_DATA === 'true';
    // if (createSampleOpportunities) {
      // 检测数据库类型（根据 DATABASE_URL 判断）
      // const databaseUrl = process.env.DATABASE_URL || '';
      // const isSQLite = databaseUrl.includes('file:') || databaseUrl.includes('sqlite');
      
      // 根据数据库类型处理 possibleResults
      // SQLite 需要 JSON 字符串，PostgreSQL 需要数组
       // PostgreSQL: 数组

      const sampleOpportunities = [
        {
          polymarketId: 'POLY-001',
          title: '2025年黄金收盘价会是多少？（4000-5000美元）',
          possibleResults:["4300-4400美元","4500-4600美元","4500-4600美元","4600-4700美元"],
          runStatus: 'idle' as const,
        },
        {
          polymarketId: 'POLY-002',
          title: '2026年美联储一月份会做出决定吗？',
          possibleResults:["下降25个基点","下降50个基点","无变化","增长25个基点"],
          runStatus: 'idle' as const,
        },
      ];

      for (const opp of sampleOpportunities) {
        const existing = await prisma.opportunity.findUnique({
          where: { polymarketId: opp.polymarketId },
        });

        if (!existing) {
          await prisma.opportunity.create({
            data: opp as any, // 使用 as any 来兼容不同的数据库类型
          });
          console.log(`创建示例机会: ${opp.title}`);
        }
      }
    // }

    console.log('数据库初始化完成');
  } catch (error) {
    console.error('数据库初始化错误:', error);
    throw error;
  } finally {
    await prisma.$disconnect();
  }
}

initDatabase()
  .then(() => {
    console.log('初始化脚本执行完成');
    process.exit(0);
  })
  .catch((error) => {
    console.error('初始化脚本执行失败:', error);
    process.exit(1);
  });

