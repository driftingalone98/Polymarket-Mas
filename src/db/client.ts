import { PrismaClient } from '@prisma/client';

// Prisma 7 仍然支持直接使用 DATABASE_URL
// 如果遇到警告，可以在 prisma.config.ts 中配置
const prisma = new PrismaClient({
  log: process.env.NODE_ENV === 'development' ? ['query', 'info', 'warn', 'error'] : ['error'],
});

export default prisma;
