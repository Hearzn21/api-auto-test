-- ============================================================
-- 手动初始化 MySQL 测试库(可选)
-- 本地默认使用 SQLite 无需执行;CI 中由 mysql service 自动完成。
-- 若本地想用 MySQL 验证,执行后按下方命令启动服务:
--   set DATABASE_URL=mysql+pymysql://file_test:file_test_123@127.0.0.1:3306/file_service
--   uvicorn server.app:app --port 8000
--   (测试侧同步设置 TEST_DB_URL 环境变量)
-- ============================================================
CREATE DATABASE IF NOT EXISTS file_service DEFAULT CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'file_test'@'%' IDENTIFIED BY 'file_test_123';
GRANT ALL PRIVILEGES ON file_service.* TO 'file_test'@'%';
FLUSH PRIVILEGES;
