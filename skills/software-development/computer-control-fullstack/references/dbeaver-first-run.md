# DBeaver 首次运行：对话框处理与连接设置

## 首次启动对话框处理

DBeaver 26.1.1 首次启动时会依次弹出两个模态对话框：

### 对话框 1: Statistics Collection（统计信息收集）
```
标题:       "Statistics collection"
说明:       DBeaver 收集匿名统计以改进产品
复选框:     "Do not share data"（默认未勾选）
按钮:       "Confirm"（右下角）
```
**处理**: 点击 `Confirm` 按钮。
- OCR 区域 (约): 窗口右下部分 `1100,700,500,250`
- OCR 找到的 Confirm 坐标 (约): `(1463, 823)` — 随窗口位置变化

### 对话框 2: Create Sample Database（创建示例数据库）
```
标题:       "Create sample database"
说明:       是否创建示例数据库以便探索 DBeaver 功能
按钮:       "Yes" | "No"（右下角）
```
**处理**: 点击 `No` 按钮。
- OCR 区域 (约): `1000,600,600,300`
- OCR 找到的 No 坐标 (约): `(1375, 731)` — 随窗口位置变化

## DBeaver 窗口与对话框位置

| 元素 | 典型位置 (x, y, w, h) |
|------|----------------------|
| DBeaver 主窗口 | (114, 114, 1920, 1200) — 最大化前约 900x450 |
| Connect to a database 对话框 | (618, 155, 912, 840) |
| 对话框底部按钮栏 | 约 Y = 880–995 |

**注意**: 实际坐标取决于窗口位置和屏幕分辨率。始终使用 `get_window_position` 获取实时位置，再用 region-bounded OCR 定位按钮。

## MySQL 连接参数（参考用）

```yaml
host: mysql3.sqlpub.com
port: 3308
user: statertly
password: iOVwbT512sZrFHf0
database: kelivo
```

### 连接配置字段
- **Host**: `mysql3.sqlpub.com`
- **Port**: `3308`
- **Database**: `kelivo`
- **Username**: `statertly`
- **Password**: `iOVwbT512sZrFHf0`

## 验证连接（在 GUI 配置之前）

推荐先用 pymysql 验证连接参数正确：

```python
import pymysql
conn = pymysql.connect(
    host='mysql3.sqlpub.com',
    port=3308,
    user='statertly',
    password='iOVwbT512sZrFHf0',
    database='kelivo',
    connect_timeout=10
)
# 成功则继续 GUI 配置
```

## DBeaver 新连接创建流程

关闭首次启动对话框后，创建新数据库连接的完整 GUI 步骤：

### 步骤 1: 打开新建连接向导

```python
# 方式 A: 快捷键（推荐）
mcp_computer_control_press_key(key="ctrl+shift+n")

# 方式 B: 菜单栏 → Database → New Database Connection
# 方式 C: 工具栏点击数据库插头图标 🔌
```

### 步骤 2: 选择数据库驱动

弹出的"Connect to a database"对话框显示驱动网格：
- **左侧分类栏**: All, Popular, SQL, NoSQL, Analytical, Files, Embedded, Timeseries, Hadoop, Full-text search, Graph databases
- **右侧驱动网格**: MySQL, MariaDB, PostgreSQL, Oracle, SQL Server, SQLite 等

```python
# OCR 定位 MySQL 并点击
# 对话框典型位置: (618, 155, 912, 840)
result = mcp_computer_control_screen_ocr_easy(region="800,300,800,600")
# 在 result.items 中找到文本 "MySQL"，获取 center 坐标
# 绝对坐标 = region_left + center_x, region_top + center_y
# MySQL 图标大约在区域 (800+430, 300+130) = (1230, 430) 附近
```

### 步骤 3: 点击 Next

按钮位于对话框底部 Y ≈ 880-995：

```python
ocr = mcp_computer_control_screen_ocr_easy(region="618,880,912,120")
# 找到 "Next" → 获取 center 坐标
# 典型绝对坐标: (1130, 946) — 随窗口位置变化
```

### 步骤 4: 填写连接信息

进入 MySQL 设置页后（确认右上角有 MySQL 标志）填写：

| 字段 | 值示例 |
|------|--------|
| **Host** | `mysql3.sqlpub.com` |
| **Port** | `3308` |
| **Database** | `kelivo` |
| **Username** | `statertly` |
| **Password** | `iOVwbT512sZrFHf0` |

```python
# 找到 Host 输入框并填写
# 注意：输入框坐标需要通过 OCR 定位标签或输入框本身
# 填写后点击 Port 或按 Tab 键切换到下一字段
# 推荐先用 pymysql 验证连接参数（见下方），确认无误后在 GUI 配置
```

### 步骤 5: 测试连接并完成

1. 点击 **Test Connection** 验证
2. 点击 **Finish** 完成

### 重要: 先 CLI 验证再 GUI 配置

在 GUI 操作前，先用 pymysql 验证连接参数，避免在 GUI 中反复试错：

```python
import pymysql
conn = pymysql.connect(
    host='mysql3.sqlpub.com', port=3308,
    user='statertly', password='iOVwbT512sZrFHf0',
    database='kelivo', connect_timeout=10
)
# 成功后再进行 GUI 配置
```

## 已知表结构

**数据库**: `kelivo`, **MySQL 版本**: `8.4.3-SQLPub-0.0.1`

### `memories` 表（0 行）
| 字段 | 类型 | 约束 |
|------|------|------|
| id | bigint | NO, PRI |
| content | text | NO |
| agent_id | varchar(64) | NO, MUL |
| tags | varchar(512) | YES |
| importance | tinyint | YES, MUL |
| access_count | int | YES |
| created_at | datetime | YES, MUL |
| updated_at | datetime | YES |

### `sessions` 表（0 行）
| 字段 | 类型 | 约束 |
|------|------|------|
| id | bigint | NO, PRI |
| session_id | varchar(128) | NO, UNI |
| agent_id | varchar(64) | NO |
| summary | text | YES |
| created_at | datetime | YES |
| updated_at | datetime | YES |
