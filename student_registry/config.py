"""数据库与应用配置，请根据本机 MySQL 修改 DB_CONFIG。"""

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "123456",
    "database": "student_registry",
    "charset": "utf8mb4",
}

# 附件本地存储目录（相对项目根目录）
ATTACHMENT_DIR = "attachments"

# 默认测试账号（init.sql 导入后可用）
# 管理员: admin / admin123
# 学生:   student01 / 123456  (学号 2021001001)
