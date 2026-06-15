# 学籍管理系统（C/S）

Python + Tkinter + MySQL 实现的学籍管理桌面客户端（C/S 架构）。

## 1. 环境准备

- Python 3.10+
- MySQL 8.0

安装依赖：

```bash
cd student_registry
pip install -r requirements.txt
```

## 2. 初始化数据库

1. 打开 MySQL Workbench 或命令行
2. 执行 `sql/init.sql`
3. 修改 `config.py` 中的 `DB_CONFIG`（host、user、password）

## 3. 启动系统

```bash
python main.py
```

## 4. 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |
| 学生 | student01 | 123456 |

学生账号绑定学号 `2021001001`（张三）。

## 5. 项目结构

```
student_registry/
├── main.py              # 程序入口
├── config.py            # 数据库配置
├── backend/
│   ├── db.py            # 数据库连接
│   └── services.py      # 业务服务层
├── ui/
│   ├── login_window.py  # 登录界面
│   ├── main_window.py   # 主窗口
│   └── widgets/         # 各功能页面
├── sql/init.sql         # 建库脚本（含触发器/存储过程/函数）
├── attachments/         # 附件存储目录（运行时自动创建）
└── sample_grades.csv    # 成绩批量导入示例
```

## 6. 数据库高级特性

| 类型 | 名称 | 用途 |
|------|------|------|
| 函数 | `fn_calc_gpa` | 计算学生 GPA |
| 存储过程 | `sp_transfer_major` | 专业变更（事务） |
| 存储过程 | `sp_batch_import_grades` | 批量导入成绩（事务） |
| 触发器 | `trg_after_major_change_insert` | 变更后更新学生当前专业 |
| 触发器 | `trg_grade_before_insert/update` | 成绩范围校验 |

## 7. 功能模块

- 用户登录 / 改密 / 账号管理
- 学生信息管理
- 专业管理与专业变更
- 奖惩管理
- 课程与成绩管理（含 CSV 批量导入）
- 附件上传（图片/视频/文档）
- 统计报表

## 8. 验收演示建议

1. 管理员登录，查看学生列表与统计报表
2. 演示专业变更（调用存储过程 + 触发器）
3. 演示成绩录入与 CSV 批量导入（事务）
4. 查看学生 GPA（函数）
5. 上传学生证件照或奖惩附件
6. 学生账号登录，仅查看本人数据
