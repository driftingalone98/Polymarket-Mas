/**
 * 数据库客户端切换工具
 * 根据环境变量自动选择使用 PostgreSQL 或 SQLite
 */

import { PrismaClient } from '@prisma/client';

// 根据环境变量决定使用哪个数据库
const useSQLite = process.env.USE_SQLITE === 'true';

const prisma = new PrismaClient({
  log: ['query', 'info', 'warn', 'error'],
});

if (useSQLite) {
  console.log('使用 SQLite 数据库（测试模式）');
  console.log('注意：请确保已运行 npm run prisma:generate:sqlite');
} else {
  console.log('使用 PostgreSQL 数据库（生产模式）');
}

export default prisma;

