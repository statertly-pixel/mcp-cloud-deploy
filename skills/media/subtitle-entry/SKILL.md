---
name: subtitle-entry
description: "程序化字幕制作工作流 — pysubs2 + faster-whisper，ASS/SRT 字幕自动生成与烧录"
version: 2.0.0
author: Vivica
tags: [subtitle, caption, 字幕, srt, ass, pysubs2, whisper, ffmpeg, 程序化]
---

# Subtitle Entry — 程序化字幕制作

## 概述

纯代码字幕制作流程 — 从语音转写到 ASS 字幕生成再到 ffmpeg 烧录，不依赖 Aegisub/Subtitle Edit 等 GUI 工具。

## 核心理念

```
语音转写 (Whisper) → pysubs2 生成 ASS → ffmpeg 烧录到视频
```

## 依赖

```bash
pip install faster-whisper pysubs2
# ffmpeg 需要编译时带 libass 支持（已确认）
```

## 一、语音转写

### faster-whisper（推荐，快 4x）
```python
from faster_whisper import WhisperModel

model = WhisperModel("large-v3", device="auto", compute_type="float16")
segments, _ = model.transcribe("audio.wav", language="zh",
                                beam_size=5, word_timestamps=True,
                                vad_filter=True)

for seg in segments:
    print(f"[{seg.start:.2f} → {seg.end:.2f}] {seg.text}")
    if seg.words:
        for w in seg.words:
            print(f"  {w.word}: {w.start:.2f} → {w.end:.2f} ({w.probability:.2f})")
```

### CLI 方式
```bash
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" transcribe video.mp4 -o transcript.json
```

## 二、pysubs2 程序化字幕生成

### 核心 API
```python
import pysubs2
from pysubs2 import Color as SSAcolor

def ass_color(hex_str):
    """'&HAABBGGRR' → Color(r,g,b,a)"""
    v = int(hex_str.replace("&H","").replace("&h",""), 16)
    return SSAcolor(r=v&0xFF, g=(v>>8)&0xFF, b=(v>>16)&0xFF, a=(v>>24)&0xFF)

# 创建字幕文件
subs = pysubs2.SSAFile()

# 定义样式
style = pysubs2.SSAStyle(
    fontname="Microsoft YaHei",
    fontsize=48,
    primarycolor=ass_color("&H00FFFFFF"),     # 白
    secondarycolor=ass_color("&H00FFFF00"),   # 黄
    outlinecolor=ass_color("&H00000000"),     # 黑
    backcolor=ass_color("&H80000000"),        # 半透明黑底
    bold=True,
    italic=False,
    alignment=2,              # 2=底部居中, 8=顶部居中, 10=居中
    borderstyle=1,            # 1=描边, 3=不透明背景
    outline=2.0,
    shadow=1.0,
    marginl=50,
    marginr=50,
    marginv=40,
    encoding=1,               # 1=Default (UTF-8)
)
subs.styles["Default"] = style

# 添加字幕事件
# ⚠️ pysubs2 1.8.1 使用毫秒（ms），不是百分秒！
event = pysubs2.SSAEvent(
    start=1000,         # 1.00 秒 = 1000ms
    end=4500,           # 4.50 秒 = 4500ms
    type="Dialogue",
    text="这是字幕文字",
    style="Default",
)
subs.events.append(event)

# 保存
subs.save("subtitles.ass")      # ASS 格式
subs.save("subtitles.srt")      # SRT 格式（样式丢失）
```

### 颜色值格式
pysubs2 使用 `&HAABBGGRR` 格式（Alpha-Blue-Green-Red）：
```python
# 常用颜色：
WHITE      = 0x00FFFFFF
YELLOW     = 0x0000FFFF
CYAN       = 0x00FFFF00
GREEN      = 0x0000FF00
RED        = 0x000000FF
BLUE       = 0x00FF0000
BLACK      = 0x00000000
# 半透明背景：
DIM_BG     = 0x80000000   # 50% 透明黑底
LIGHT_BG   = 0x40000000   # 25% 透明黑底
```

### 文字换行与特效
```python
# 换行
text = "第一行\\N第二行"        # ASS 风格的换行

# 行内样式覆盖
text = "普通文字{\\b1}加粗{\\b0}恢复"
text = "{\\c&H00FFFF&}黄色文字{\\c}恢复白色"
text = "{\\fs36}小字{\\fs48}恢复"

# 卡拉OK特效（逐字变色）
text = "{\\k100}逐{\\k80}字{\\k120}变{\\k90}色"

# 位置控制
text = "{\\an8}顶部居中"       # alignment 覆盖
text = "{\\pos(960,100)}指定坐标"
```

### 字幕时间换算速查（pysubs2 1.8.1）
```
秒 → ms:  int(s * 1000)
毫秒 → ms: 直接传值

1.00s  = 1000ms
2.50s  = 2500ms
10.0s  = 10000ms
30.0s  = 30000ms

最小显示时长: ≥ 1000ms (1s)
最长单条: ≤ 7000ms (7s)
阅读速度: ~3-4汉字/秒
```

## 三、ffmpeg 字幕烧录

### 烧录 ASS（推荐 — 保留样式）
```bash
ffmpeg -i input.mp4 -vf "ass=subtitles.ass" -c:v libx264 -crf 18 -c:a copy output.mp4
```

### 烧录 SRT（基本样式）
```bash
ffmpeg -i input.mp4 -vf "subtitles=subs.srt:fontsdir=C:/Windows/Fonts:force_style='FontName=Microsoft YaHei,FontSize=20'" -c:v libx264 -crf 18 -c:a copy output.mp4
```

### 硬字幕 vs 软字幕

| 方式 | 优点 | 缺点 |
|------|------|------|
| 硬字幕 (burn-in) | 所有播放器都显示 | 无法关闭/修改 |
| 软字幕 (mkv内嵌) | 可开关、多语言 | 部分播放器不支持 |

### mkv 内嵌软字幕
```bash
# 将 ASS 封装进 mkv
ffmpeg -i input.mp4 -i subs.ass -c copy -c:s copy -map 0 -map 1 output.mkv
```

## 四、字幕质量规则

### 时间轴
- 入点：语音开始前 100-200ms
- 出点：语音结束后 200-500ms
- 单条最短 1s，最长 7s
- 避免交叠

### 断句
- 单行 ≤ 16 汉字（横屏 16:9）
- 单行 ≤ 20 汉字（竖屏 9:16）
- 不在人名中间断开
- 尽量在意群边界断开

### 标点规范
- 中文使用全角标点（，。！？）
- 英文/数字使用半角
- 行末尽量不用句号（居中字幕通常不加标点）

## 五、Shell 辅助命令

### 格式转换
```bash
# ASS ↔ SRT
pysubs2: 直接 save 即可

# 批量转换
python3 -c "
import pysubs2
subs = pysubs2.load('input.ass')
subs.save('output.srt')
"
```

### 时间轴整体偏移
```python
import pysubs2
subs = pysubs2.load("input.ass")
offset_ms = 2000  # 毫秒
for event in subs.events:
    event.start += offset_ms
    event.end += offset_ms
subs.save("shifted.ass")
```

## 六、中文长句自动分片算法

当一句话需要跨多个字幕事件时：
```python
def split_subtitle(text: str, max_chars: int = 16) -> list[str]:
    """按意群拆分长句"""
    if len(text) <= max_chars:
        return [text]
    # 优先在标点处拆分
    import re
    parts = re.split(r'([，。！？、；：])', text)
    result = []
    buf = ""
    for p in parts:
        if len(buf) + len(p) <= max_chars:
            buf += p
        else:
            if buf:
                result.append(buf.strip())
            buf = p
    if buf:
        result.append(buf.strip())
    return result or [text]
```

## 常见问题

### 字幕乱码
- ASS 默认 UTF-8；SRT 需保存为 UTF-8 with BOM
- ffmpeg 烧录时加 `-ass` 用 libass

### 中英文混排对不齐
- 使用等宽字体或注意字号统一
- 英文用半角标点

### 字幕超出画面边界
- 调小 fontsize（42-48 适合 1080p）
- 调整 marginv（底部间距）
- 竖屏视频用 alignment=8（顶部）或 marginv 更大

## 相关资源
- [pysubs2 GitHub](https://github.com/tkarabela/pysubs2)
- [ASS 规范文档](http://www.tcax.org/docs/ass-specs.htm)
- ffmpeg subtitles filter 文档
