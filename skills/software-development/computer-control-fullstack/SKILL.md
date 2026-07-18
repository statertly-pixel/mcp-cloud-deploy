---
name: computer-control-fullstack
description: 全栈计算机控制集成 — GUI+MCP+CLI+TUI 四种操控方式，用于读取屏幕信息并操控 Windows 系统
---

# 全栈计算机控制 (GUI+MCP+CLI+TUI)

## 概述
整合 4 种操控方式以最快效率读取屏幕信息并操控 Windows 11 系统。

## 技术栈

### GUI (图形界面)
- **pyautogui 0.9.54** — 鼠标移动/点击/拖拽、键盘输入、屏幕截图、图像定位
- **mss 10.2.0** — 超快速屏幕截图（比 pyautogui 快 10x+）
- **keyboard 0.13.5** — 键盘事件监听
- **pynput 1.8.2** — 鼠标/键盘精确控制

### MCP (Model Context Protocol)
- **computer-control MCP 服务器** — 43 个工具，部署于 `~/AppData/Local/hermes/mcp-servers/computer-control.py`
- 运行在 python3 (3.14.6)，Windows 11 2560x1600
- 通过 `hermes mcp remove` + `hermes mcp add` 重启

### CLI (命令行)
- **terminal tool** — 任意 shell 命令执行
- **run_command** (MCP tool) — 子进程命令执行

### TUI (终端界面)
- **rich 14.3.3** — 格式化终端输出
- **click 8.3.1** — CLI 参数解析
- **prompt_toolkit 3.0.52** — 交互式终端

## 高级能力

### OCR 屏幕文字读取
- **Tesseract 5.4.0** — 本地快速 OCR，支持中英文 (`chi_sim+eng`)
  - 安装路径: `C:\Program Files\Tesseract-OCR\tesseract.exe`
  - Python 封装: `pytesseract 0.3.13`
- **EasyOCR 1.7.2** — 深度学习 OCR（更准确，CPU 推理）

### 图像分析
- **OpenCV 4.13.0** — 模板匹配、边缘检测、色彩分析
- **numpy 2.5.0** — 数组运算
- **pillow 12.2.0** — 图像处理

### 窗口管理
- **PyGetWindow 0.0.9** — 窗口枚举/激活/移动/缩放

### 剪贴板
- **pyperclip 1.11.0** — 读写系统剪贴板

## MCP 工具清单 (43 个)

### 鼠标操控 (7)
`get_cursor_position`, `mouse_move`, `mouse_click`, `mouse_double_click`, `mouse_right_click`, `mouse_drag`, `scroll`

### 键盘操控 (5)
`type_text`, `press_key`, `hotkey`, `key_down`, `key_up`

### 屏幕截图 (6)
`screenshot`, `screenshot_region`, `get_screen_size`, `get_pixel_color`, `locate_on_screen`, `list_screenshots`

### OCR 读取 (3)
`screen_ocr` (Tesseract，快速), `screen_ocr_easy` (EasyOCR，更准), `screen_find_text` (定位文字)

### 图像分析 (4)
`screen_analyze_region` (色彩/亮度/边缘), `screen_find_color` (颜色定位), `screen_template_match` (模板匹配), `screen_find_buttons` (按钮检测)

### 窗口管理 (8)
`list_all_windows`, `get_active_window`, `get_window_position`, `focus_window`, `minimize_window`, `maximize_window`, `resize_window`, `move_window`

### 剪贴板 (2)
`clipboard_get`, `clipboard_set`

### 应用启动 (3)
`launch_app`, `open_url`, `run_command`

### 智能分析 (1)
`screen_smart_analyze` — 一次调用返回 OCR+色彩+边缘+活跃窗口

### 系统 (4)
`get_platform_info`, `list_monitors`, `wait`, `get_available_tools`

## 工作流程

### 快速屏幕阅读
1. `screenshot` → 获取全屏图片路径
2. `screen_ocr` → 读取区域文字
3. `screen_smart_analyze` → 一次获取全部信息

### 精准定位操控
1. `screen_find_text("搜索词")` → 定位文字坐标
2. `mouse_move(x, y)` + `mouse_click()` → 点击
3. `type_text("内容")` → 输入

### 窗口管理
1. `list_all_windows` → 查看所有窗口
2. `focus_window("标题")` → 激活窗口
3. `get_window_position("标题")` → 获取位置

## 已知工具问题

### `hotkey` 参数不匹配
`mcp_computer_control_hotkey` 的模式声明参数为 `keys`，但实际实现会报 `unexpected keyword argument 'keys'`。**不要使用 `hotkey` 工具**，使用 `press_key` 代替：

```python
# 错误（参数被拒）：
mcp_computer_control_hotkey(keys="ctrl+shift+n")

# 正确：
mcp_computer_control_press_key(key="ctrl+shift+n")
```

`press_key` 支持 `+` 连接组合键，如 `ctrl+shift+n`、`alt+f4`、`win+r`。

## 实用工作流

### 部署并配置 Windows GUI 应用程序

当需要下载、安装并配置一个 Windows GUI 应用时（如 DBeaver、数据库工具、IDE 等）：

#### 步骤 1: 下载并解压
```bash
# 便携版（ZIP）——推荐，无需管理员权限
curl -L -o /c/Users/state/Downloads/app.zip "<download_url>"
unzip -o /c/Users/state/Downloads/app.zip -d /c/Users/state/Downloads/app/
```

#### 步骤 2: 启动应用程序
```python
mcp_computer_control_launch_app(app_path="C:\\Users\\state\\Downloads\\app\\app.exe")
```

#### 步骤 3: 处理首次启动对话框
很多应用程序首次启动会弹出统计收集、使用须知、示例数据库等对话框。使用 OCR 找到按钮并关闭：

```python
# 1）先激活窗口
mcp_computer_control_focus_window(window_title_substring="AppName")

# 2）使用 EasyOCR 在对话框区域找到按钮坐标
#    先用 get_window_position 确定窗口位置，再用 region 限定 OCR 范围
ocr = mcp_computer_control_screen_ocr_easy(region="left,top,width,height")
# OCR 返回的坐标是相对于 region 的，需转换为绝对坐标：
#   abs_x = region_left + ocr_item.center[0]
#   abs_y = region_top  + ocr_item.center[1]

# 3）点击按钮
mcp_computer_control_mouse_click(x=abs_x, y=abs_y)
```

#### 步骤 4: 使用 OCR 引导的点击模式
通用流程：`OCR 定位按钮 → 计算绝对坐标 → 点击`

```python
# 定位按钮（推荐 EasyOCR，更准确）
result = mcp_computer_control_screen_find_text(
    target="ButtonText",
    method="easyocr",
    region="x,y,width,height"  # 限定搜索区域加速
)
# 如果找到，result.positions 包含坐标

# 或者：在已知区域 OCR 并提取坐标
ocr = mcp_computer_control_screen_ocr_easy(region="x,y,w,h")
# 从 ocr.items 中找到目标文本，用 center 坐标计算绝对位置

# 备用：使用按钮检测
buttons = mcp_computer_control_screen_find_buttons()
```

#### 步骤 5: 用 CLI/Python 验证后再用 GUI 配置
对于数据库/API 类的应用，先用命令行工具验证连接参数，再在 GUI 中配置：

```python
# 在 GUI 配置前先用 Python 验证
import pymysql  # 或 psycopg2, redis 等
conn = pymysql.connect(
    host=host, port=port, user=user,
    password=password, database=db,
    connect_timeout=10
)
# 成功后再进行 GUI 配置
```

### 数据库工具首次设置通用流程（以 DBeaver 为例）

1. **下载** DBeaver Community (ZIP 便携版): `https://dbeaver.io/files/dbeaver-ce-latest-windows-x86_64.zip`
2. **解压并启动**: `unzip` → `launch_app`
3. **关闭统计收集对话框**: 找到 "Confirm" 按钮并点击
4. **关闭示例数据库对话框**: 点击 "No"
5. **创建连接**:
   - 快捷键 `Ctrl+Shift+N` (用 `press_key(key="ctrl+shift+n")`)
   - 在驱动选择界面选择 MySQL（或目标数据库），点击 "Next >"
   - 填写 Host, Port, Database, Username, Password
   - 点击 "Finish"

## 注意事项
- MCP 服务器更新后需要重启才生效: `hermes mcp remove computer-control` → `hermes mcp add computer-control --command python3 --args "..."` → 新会话
- EasyOCR 首次调用会下载模型（~100MB），后续缓存
- Tesseract 需设置路径: `pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'`
- DBeaver 首次运行会依次弹出两个对话框（统计收集 → 创建示例数据库），见 `references/dbeaver-first-run.md`
- SQLPub 云 MySQL REST API 使用方法，见 `references/sqlpub-api.md`
- 使用 OCR 找按钮时，先用 `get_window_position` 获取窗口位置，再用 `screen_ocr_easy` 限定在窗口区域内，减少误识别

## Chrome/Chromium CDP Protocol Notes

When building a browser-automation MCP server via Chrome DevTools Protocol:

### Runtime.evaluate 两级 result

```python
resp = cdp.send("Runtime.evaluate", {"expression": "document.title", "returnByValue": True})
# resp["result"]["result"]["value"]  ← 注意两层 result
# 正确取值：
value = resp.get("result", {}).get("result", {}).get("value", "")
# 错误（返回空）：
value = resp.get("result", {}).get("value", "")  # ❌ 少了嵌套
```

### CDP 事件会污染响应队列

启用 Page/Runtime 域后，浏览器会异步发送事件（无 id 字段的消息）。`ws.recv()` 可能拿到事件而非命令响应。**必须按 ID 过滤**：

```python
def send(method, params=None):
    msg_id += 1
    ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
    for _ in range(200):
        raw = ws.recv()
        resp = json.loads(raw)
        if "id" in resp and resp["id"] == msg_id:
            return resp  # 这是我们等的结果
        # 事件消息，扔掉继续等
```

### 等待页面加载

`Page.navigate` 立即返回，不等待页面完成。需轮询 `document.readyState`：

```python
cdp.send("Page.navigate", {"url": url})
for _ in range(30):
    time.sleep(0.5)
    ready = cdp.evaluate("document.readyState")
    if ready.get("result",{}).get("result",{}).get("value") == "complete":
        break
```
