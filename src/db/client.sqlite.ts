/**
 * SQLite数据库客户端
 * 用于测试环境
 * 
 * 使用方法：
 * 1. 运行 npm run prisma:generate:sqlite 生成SQLite客户端
 * 2. 在代码中导入此文件而不是 client.ts
 */

// 注意：需要先运行 npm run prisma:generate:sqlite
// 这会生成 SQLite 版本的 Prisma Client
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient({
  log: ['query', 'info', 'warn', 'error'],
});

export default prisma;

