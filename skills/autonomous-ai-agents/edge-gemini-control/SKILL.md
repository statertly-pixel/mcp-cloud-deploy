---
name: edge-gemini-control
description: "通过本地鼠标/键盘操控 Edge 浏览器打开 Gemini 并发送消息的自动化脚本和步骤。基于 2560x1600 屏幕测试，含可复用的 Python 脚本"
version: 1.0.0
author: Vivica
tags: [edge, gemini, automation, mouse-control, pyautogui, browser]
---

# Edge Gemini Control — 本地操控 Edge 打开 Gemini 并对话

## 概述

通过 pyautogui + mss + pyperclip 操控本地 Windows 电脑的鼠标键盘，打开 Edge 浏览器、导航到 Gemini、输入并发送消息。

## 前置条件

- Python 包：`pyautogui`, `mss`, `pyperclip`, `pygetwindow`, `pynput`
- 安装：`python3 -m pip install pyautogui mss pyperclip pygetwindow pynput`
- Edge 浏览器已安装（默认路径：`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`）
- 屏幕分辨率：**2560x1600**（其他分辨率需调整坐标）

## 已知 UI 坐标（2560x1600 屏幕，Edge 最大化）

```
Edge 浏览器顶部 Chrome（标签栏 + 地址栏 + 书签栏）: Y 0-160
书签栏区域: Y 115-155, 建议点击 Y=135
内容区域起始 Y: ~160

书签位置（从左到右，X 坐标范围，Y=135）:
  哔哩哔哩:          X 50-190  (中心 ~120)
  海南大学:           X 210-310 (中心 ~260)
  夜煞云:              X 330-490 (中心 ~410)
  Google Gemini:      X 510-660 (中心 ~585)
  硅基流动:            X 680-860 (中心 ~770)
  DeepSeek 开放平台:  X 880-1060(中心 ~970)
  自主选择专业学生...: X 1080-1260
  在怪谈里...:         X 1280-1460
  雌激素浓度:          X 1480-1610
  XToys.app:           X 1630-1760

Gemini 页面输入框（初始加载）:
  欢迎页面时:           center (1280, 840), 区域 826x626 至 1734x734  (Y:786-894)
  有对话后（页面滚动）:  输入框下移至 Y=1305-1470, 文本显示在 Y=1355 左右
  发送快捷键:            Enter（直接回车发送）, 需先点击输入框获取焦点
  发送按钮（新版 Gemini）:
    绿色圆角按钮 RGB(~3,211,142), 位于输入框右下角
    大约 X=1760-1860, Y=1410-1450（随页面滚动而变）
  > **坐标变化规律**: 每次对话增加约 400px 的内容高度，输入框相应下移
  > **推荐**: 用 Enter 发送而非点击按钮，更可靠
```

## CRITICAL: 首次 vs 后续对话输入框 UI 位置差异

这是本地自动化脚本最关键的区别，直接影响坐标定位：

| 状态 | 输入框位置 | 特点 | 典型 Y 坐标（2560x1600） |
|------|-----------|------|------------------------|
| **首次对话（欢迎页）** | 页面中央/中下方 | 大面积留白，尺寸较大，周围有提示词卡片（Suggestions），作为页面视觉焦点 | ~Y=750-850（中心 ~800） |
| **后续对话** | 页面底部固定（Sticky） | 固定在页面最底部，不随聊天记录滚动，宽度可能受侧边栏展开/折叠影响 | ~Y=1340-1400（中心 ~1367） |

### 检测技巧

在 Python 脚本中可以通过扫描屏幕像素来区分两种状态：

```python
from PIL import Image
# 扫描底部 Y=1300-1450 区域，寻找白色长条形输入框
# 如果底部有白色亮条（240+亮度），则是后续对话状态
# 如果底部没有白色亮条，只有页面背景色，则是首次对话状态
```

> **注意**：当前 Gemini Web UI 没有独立的蓝色"发送"按钮。**发送方法：按 Enter 键**（`pyautogui.press('enter')`）。输入框右侧只有模型选择器（如 "Flash"）和麦克风图标。

## 步骤流程

### Step 1: 启动 Edge 并导航到 Gemini

```python
import subprocess, time
edge_path = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
subprocess.Popen([edge_path, '--new-window', 'https://gemini.google.com'])
time.sleep(5)  # 等待加载
```

### Step 2: 最大化 Edge 窗口

```python
import pygetwindow as gw
for w in gw.getAllWindows():
    if 'Edge' in w.title or 'gemini' in w.title.lower():
        if w.isMinimized: w.restore()
        w.activate()
        w.maximize()
        time.sleep(1)
        break
```

### Step 3: 确认页面就绪

- 检查地址栏 URL 是否为 `https://gemini.google.com`
- 等待欢迎语 "需要我帮你做点什么？" 出现（首次对话）或查看页面底部是否有输入框（后续对话）
- 如果页面空白/加载中，可能需要等待网络或代理

### Step 4: 判断对话状态并点击输入框

```python
import pygetwindow as gw, pyautogui, pyperclip, time

# 确保 Edge 在前台
for w in gw.getAllWindows():
    if 'gemini' in w.title.lower() and 'Edge' in w.title:
        w.activate()
        w.maximize()
        break
time.sleep(1.5)

# 判断是首次还是后续对话
# 后续对话：输入框固定在底部 ~Y=1367
# 首次对话：输入框在中央 ~Y=800
# 建议：始终尝试点击底部 (1279, 1367)，如果页面是首次对话状态，
# 则可能需要滚轮或重新定位
pyautogui.click(1279, 1367)  # 后续对话输入框坐标
time.sleep(0.5)
```

### Step 5: 输入文字（推荐用剪贴板粘贴）

```python
# 清除已有内容
pyautogui.hotkey('ctrl', 'a')
time.sleep(0.2)
pyautogui.press('backspace')
time.sleep(0.3)

# 剪贴板粘贴（支持中文可靠）
text = '你的消息内容'
pyperclip.copy(text)
time.sleep(0.3)
pyautogui.hotkey('ctrl', 'v')
time.sleep(1.5)  # 大段文字需要更长的粘贴等待
```

> **注意**：`pyautogui.write()` 对中文支持不佳，会被 Gemini 自动补全切碎。**务必用 pyperclip + Ctrl+V 方式输入中文。** 大段文字（200字以上）粘贴后等待至少 1.5 秒。

### Step 6: 发送消息（按 Enter 而非点击按钮）

```python
pyautogui.press('enter')  # 当前 Gemini UI 无独立发送按钮，按 Enter 发送
time.sleep(30)  # Gemini 生成回复需要时间，长文本可能需要 20-40 秒
```

> **重要**：较新版本的 Gemini Web UI **没有独立的发送按钮**。不要找蓝色箭头或圆形按钮，直接按 Enter 即可。如果是首次对话（文本框中显示 "需要我帮你做点什么？"），同样用 Enter 发送。

### Step 7: 截图确认

```python
import mss
sct = mss.mss()
monitor = sct.monitors[1]
img = sct.grab(monitor)
img_pil = Image.frombytes('RGB', img.size, img.rgb)
img_pil.save('path/to/screenshot.png')

# 可选：检测是否收到回复（检查对话区域是否有新文本）
for y in range(200, h-300, 10):
    # 检查 Y 行是否有 dark 像素（文本）
    ...
```

### Step 8: 继续对话（发送新消息）

重复 Step 4-6 即可，无需重新打开 Edge。

### 完整自动化流程

```python
def check_dialog_state():
    """检测当前 Gemini 是首次对话还是后续对话"""
    # 方法1：扫描底部 Y=1300-1450 是否有白色输入框
    # 方法2：检查 Edge 窗口标题是否包含已有对话的标题
    # 方法3：尝试点击底部 (1279, 1367)，如果点击后页面滚动则为首屏
    pass

def send_to_gemini(message, wait_time=30):
    """发送消息到 Gemini（自动适配后续对话状态）"""
    # 激活 Edge
    for w in gw.getAllWindows():
        if 'gemini' in w.title.lower() and 'Edge' in w.title:
            w.activate()
            w.maximize()
            break
    time.sleep(1.5)
    
    # 点击输入框（后续对话固定在底部）
    pyautogui.click(1279, 1367)
    time.sleep(0.5)
    
    # 清除 + 粘贴
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.2)
    pyautogui.press('backspace')
    time.sleep(0.3)
    pyperclip.copy(message)
    time.sleep(0.3)
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(1.5)
    
    # 发送
    pyautogui.press('enter')
    time.sleep(wait_time)
```

## 完整可复用脚本

```python
#!/usr/bin/env python3
"""Edge Gemini Control - 快速打开 Gemini 并发送消息"""
import subprocess, time, pyautogui, pyperclip, pygetwindow as gw

EDGE_PATH = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
GEMINI_URL = 'https://gemini.google.com'
INPUT_X, INPUT_Y = 1280, 840   # 输入框中心（初始页面，有对话后会下移）
# 更可靠的方式：扫描白色输入框区域
SCREEN_H = 1600  # 自动检测
SEND_BY_ENTER = True           # 用 Enter 发送（比点击按钮更可靠）

def open_gemini():
    subprocess.Popen([EDGE_PATH, '--new-window', GEMINI_URL])
    time.sleep(5)
    for w in gw.getAllWindows():
        if 'gemini' in w.title.lower() or 'Edge' in w.title:
            if w.isMinimized: w.restore()
            w.activate(); w.maximize(); break
    time.sleep(1)

def send_message(text, input_y=None):
    \"\"\"发送消息到 Gemini。input_y 为输入框 Y 坐标，None 则自动检测\"\"\"
    # 点击输入框
    if input_y is None:
        # 自动检测：扫描中心 X 查找白色输入区域中的文本
        input_y = 840  # 初始默认
        for test_y in range(800, 1550, 10):
            r, g, b = pyautogui.pixel(1280, test_y)
            if r > 250 and g > 250 and b > 250:
                input_y = test_y + 60  # 往下偏移到输入框中间
                break
    
    pyautogui.click(1280, input_y)
    time.sleep(0.5)
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.2)
    pyautogui.press('delete')
    time.sleep(0.3)
    pyperclip.copy(text)
    time.sleep(0.3)
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(1)
    
    # 用 Enter 发送（最可靠的方式）
    if SEND_BY_ENTER:
        pyautogui.press('enter')
    else:
        pyautogui.click(SEND_X, SEND_Y)
    
    time.sleep(3)
    return input_y

def take_screenshot(path='gemini_screenshot.png'):
    pyautogui.screenshot().save(path)
    return path

if __name__ == '__main__':
    open_gemini()
    send_message('你好 Gemini！')
    take_screenshot()
```

## 常见问题

### 屏幕分辨率不同
- 输入框位置会偏移。用 `pyautogui.size()` 获取当前分辨率，按比例缩放坐标
- 或使用 `mss` 截屏后用 OCR/图像匹配定位

### Gemini 页面空白
- 中国大陆需代理/VPN 才能访问 Gemini
- 检查 Edge 的代理设置或点击"夜煞云"书签先开启代理

### 中文输入乱码
- 使用 `pyperclip.copy()` + `Ctrl+V`，不要用 `pyautogui.write()`
- pyautogui.write 对 CJK 字符支持不可靠

### Edge 窗口找不到
- 检查 `pygetwindow` 是否安装
- 尝试更宽泛的标题匹配（如只搜 'Edge'）
