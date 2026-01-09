-- 创建 PostgreSQL 数据库
-- 使用方法: psql -U postgres -h localhost -f scripts/create-database.sql

-- 检查数据库是否存在，如果不存在则创建
SELECT 'CREATE DATABASE polymarket_db'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'polymarket_db')\gexec

-- 或者直接创建（如果已存在会报错，可以忽略）
-- CREATE DATABASE polymarket_db;

