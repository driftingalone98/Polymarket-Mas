#!/usr/bin/env ts-node
/**
 * 创建 PostgreSQL 数据库脚本
 * 如果数据库不存在，则创建它
 */
import { Pool } from 'pg';
import * as dotenv from 'dotenv';
import * as path from 'path';

// 加载环境变量
dotenv.config({ path: path.join(__dirname, '../.env') });

const DATABASE_URL = process.env.DATABASE_URL;

if (!DATABASE_URL) {
  console.error('❌ DATABASE_URL 环境变量未设置');
  process.exit(1);
}

// 解析数据库连接字符串
// 格式: postgresql://user:password@host:port/database
const urlMatch = DATABASE_URL.match(/postgresql:\/\/([^:]+):([^@]+)@([^:]+):(\d+)\/(.+)/);

if (!urlMatch) {
  console.error('❌ DATABASE_URL 格式错误');
  process.exit(1);
}

const [, user, password, host, port, database] = urlMatch;

// 连接到默认的 postgres 数据库来创建新数据库
const adminPool = new Pool({
  host,
  port: parseInt(port),
  user,
  password,
  database: 'postgres', // 连接到默认数据库
});

async function createDatabase() {
  try {
    console.log(`🔍 检查数据库 "${database}" 是否存在...`);

    // 检查数据库是否存在
    const checkResult = await adminPool.query(
      `SELECT 1 FROM pg_database WHERE datname = $1`,
      [database]
    );

    if (checkResult.rows.length > 0) {
      console.log(`✅ 数据库 "${database}" 已存在`);
      await adminPool.end();
      return;
    }

    // 创建数据库
    console.log(`📦 正在创建数据库 "${database}"...`);
    
    // 注意：CREATE DATABASE 不能在事务中执行，需要设置 autocommit
    await adminPool.query(`CREATE DATABASE ${database}`);
    
    console.log(`✅ 数据库 "${database}" 创建成功！`);
    
    await adminPool.end();
  } catch (error: any) {
    console.error(`❌ 创建数据库失败: ${error.message}`);
    if (error.code === '42P04') {
      console.log(`ℹ️  数据库 "${database}" 可能已经存在`);
    }
    await adminPool.end();
    process.exit(1);
  }
}

createDatabase();

