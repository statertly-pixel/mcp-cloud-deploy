---
name: video-editing
description: "纯代码视频自动剪辑管线 — ffmpeg + Python 全流程，无需 GUI 软件"
version: 2.2.0
author: Vivica
tags: [video, editing, 剪辑, ffmpeg, moviepy, pipeline, automation]
---

# Video Editing — 纯代码视频自动剪辑管线

## 概述

本 skill 定义了 **纯代码、无需 GUI 软件** 的视频剪辑工作流。所有剪辑操作通过 ffmpeg + Python 完成，不依赖 Premiere / 剪映 / DaVinci。适用于：
- 文案驱动的自动剪辑（用户给视频 + 文案 → 出成品）
- 大批量处理
- 服务端/无头环境

## 核心理念

```
输入: video.mp4 + 文案.txt (+ BGM.mp3)
  │
  ├── 1. faster-whisper 语音转写 → word-level 时间戳
  ├── 2. 文案 ↔ 转写结果模糊对齐
  ├── 3. 按时间线裁剪片段
  ├── 4. 片段合并 + 转场效果 (xfade)
  ├── 5. pysubs2 生成 ASS 字幕 → ffmpeg 烧录
  ├── 6. loudnorm 响度规范化 + BGM 混音 + ducking
  └── 7. H.264/H.265 最终编码

输出: output.mp4
```

## 环境要求

```bash
# 已安装 (验证)
ffmpeg -version        # ≥ 8.0, 需含 libx264, libx265, libass, loudnorm

# Python 库 (通过 python3 -m pip install)
pip install moviepy ffmpeg-python faster-whisper pysubs2 librosa pydub audiotsm
```

## 自动化脚本

核心脚本 `video_pipeline.py` 位于 `%LOCALAPPDATA%/hermes/scripts/video_pipeline.py`。

### Git Bash 路径
```bash
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py"
```

### Windows CMD 路径
```bat
python3 "%LOCALAPPDATA%\hermes\scripts\video_pipeline.py"
```

### 子命令一览

| 命令 | 功能 | 典型用法 |
|------|------|---------|
| `transcribe` | 语音转写 → word-level JSON | 用于查看原片说了什么 |
| `align` | 文案 ↔ 转写结果对齐 | 生成时间线 |
| `cut` | 按时间线裁剪片段 | 单独裁剪 |
| `subtitle` | 生成 ASS 字幕 | 纯字幕制作 |
| `concat` | 合并 + 转场 | 合成最终视频 |
| `audio` | 响度规范 + BGM 混音 | 音频后期 |
| `render` | 最终编码输出 | 压制成品 |
| `pipeline` | **全自动端到端** | 一键出片 |

### 快速上手：一键管线

```bash
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" pipeline input.mp4 \
    --script script.txt \
    --bgm music.mp3 \
    --output final.mp4
```

### 分步使用：先看转写再决策

```bash
# 1. 先转写，看原片说了什么
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" transcribe input.mp4 \
    -o transcript.json

# 2. 把文案写入 script.txt
# 3. 对齐
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" align transcript.json \
    script.txt -o timeline.json

# 4. 编辑 timeline.json 中不满意的 segment（手动微调 start/end）
# 5. 裁剪 → 合并 → 字幕 → 输出
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" cut input.mp4 \
    -t timeline.json -o clips/
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" concat clips/ \
    --transition 15 -o concat.mp4
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" subtitle timeline.json \
    -o subtitles.ass
# 烧录字幕 (独立步骤)
ffmpeg -i concat.mp4 -vf "ass=subtitles.ass" -c:v libx264 -crf 18 -c:a copy output.mp4
```

## 核心 ffmpeg 命令速查

### 裁剪 (精确到帧)
```bash
ffmpeg -ss 00:01:30.000 -i input.mp4 -t 00:00:15.000 -c copy clip.mp4
# 注意: -ss 放 -i 前 = 关键帧精确 (快); -ss 放 -i 后 = 帧精确 (慢)
# 精确裁剪:
ffmpeg -ss 00:01:30.000 -i input.mp4 -t 00:00:15.000 \
    -c:v libx264 -crf 18 -preset fast -c:a aac clip.mp4
```

### 合并 (concat demuxer—无转场，无损)
```bash
# 创建 file list（确保所有片段编码/分辨率一致）
echo file 'clip1.mp4' > list.txt
echo file 'clip2.mp4' >> list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy merged.mp4
```

### 合并 (filter_complex—编码/分辨率不一致时可用)
当各片段编码或分辨率不同时，concat demuxer 会失败。用 filter_complex 统一转码合并：
```bash
ffmpeg -y -i clip1.mp4 -i clip2.mp4 -i clip3.mp4 \
  -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1" \
  -c:v libx264 -crf 18 -preset fast \
  -c:a aac -b:a 192k merged.mp4
```
n 为片段数量，v=1/a=1 表示单视频流单音频流输出。此方式自动统一编码，但需要重编码（较慢）。

### 合并 + 转场 (xfade—有转场，需重编码)
```bash
# 两个片段交叉溶解
ffmpeg -i clip1.mp4 -i clip2.mp4 \
    -filter_complex "\
        [0:v][1:v]xfade=transition=fade:duration=0.5:offset=9.5[v];\
        [0:a][1:a]acrossfade=d=0.5:c1=nofade:c2=nofade[a]" \
    -map "[v]" -map "[a]" -c:v libx264 -crf 18 merged.mp4
```

### 烧录 ASS 字幕
```bash
ffmpeg -i input.mp4 -vf "ass=subtitles.ass" -c:v libx264 -crf 18 -c:a copy output.mp4
# 也支持 SRT:
ffmpeg -i input.mp4 -vf "subtitles=subs.srt" -c:v libx264 -crf 18 -c:a copy output.mp4
```

### 淡入淡出 (fade in/out)
```bash
# 开头1秒淡入 + 结尾1.5秒淡出（假设视频总长 113s）
ffmpeg -i input.mp4 \
  -vf "fade=t=in:st=0:d=1,fade=t=out:st=111.5:d=1.5" \
  -af "afade=t=in:st=0:d=1,afade=t=out:st=111.5:d=1.5" \
  -c:v libx264 -crf 18 -c:a aac -b:a 192k output.mp4
```

### 竖屏→横屏处理 (scale + pad)
当素材中有竖屏片段（如 720×1280）需要混入 1280×720 横片时，先预处理：
```bash
ffmpeg -i vertical.mp4 \
  -vf "scale=1280:720:force_original_aspect_ratio=decrease,\
       pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=black" \
  -c:v libx264 -crf 18 -c:a aac padded.mp4
```

### 提取/替换音频
```bash
# 提取
ffmpeg -i input.mp4 -vn -acodec pcm_s16le -ar 16000 audio.wav
# 替换音频
ffmpeg -i video.mp4 -i new_audio.wav -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 output.mp4
```

### 响度规范化 (LUFS)
```bash
# 单通快速
ffmpeg -i input.mp4 -af "loudnorm=I=-16:LRA=7:TP=-1.5" -c:v copy -c:a aac output.mp4
# 双通精确 (脚本自动做)
```

### BGM 混音 + Ducking
```bash
# 侧链压缩: 人声出现时 BGM 自动降低
ffmpeg -i speech.mp4 -i bgm.mp3 \
    -filter_complex "\
        [1:a]volume=-20dB[bgm];\
        [0:a]asplit[audio][side];\
        [bgm][side]sidechaincompress=threshold=-25dB:ratio=4:attack=10:release=500[bgm_ducked];\
        [audio][bgm_ducked]amix=inputs=2:duration=first" \
    -c:v copy -c:a aac output.mp4
```

### 变速 (无音调变化)
```bash
# 视频 1.5x + 音频 atempo
ffmpeg -i input.mp4 -filter_complex "\
    [0:v]setpts=PTS/1.5[v];\
    [0:a]atempo=1.5[a]" \
    -map "[v]" -map "[a]" output.mp4
```

### pysubs2 程序化字幕（v1.8.1 API — 时间单位是毫秒！）

```python
import pysubs2
from pysubs2 import Color as SSAcolor

subs = pysubs2.SSAFile()

def ass_color(hex_str):
    """'&HAABBGGRR' → Color(r,g,b,a)"""
    v = int(hex_str.replace("&H","").replace("&h",""), 16)
    return SSAcolor(r=v&0xFF, g=(v>>8)&0xFF, b=(v>>16)&0xFF, a=(v>>24)&0xFF)

style = pysubs2.SSAStyle(
    fontname="Microsoft YaHei",
    fontsize=48,
    primarycolor=ass_color("&H00FFFFFF"),
    bold=True,
    alignment=2,          # 底部居中
    outline=2,
    shadow=1,
    marginv=40,
    encoding=1,
)
subs.styles["Default"] = style

# ⚠️ pysubs2 1.8.1 使用毫秒（ms），不是百分秒！
event = pysubs2.SSAEvent(
    start=1000,       # 1.00 秒 = 1000ms
    end=4500,         # 4.50 秒 = 4500ms
    type="Dialogue",
    text="字幕文字",
)
subs.events.append(event)
subs.save("output.ass")
```

### 字幕时间换算
```
毫秒 → pysubs2: 直接传入 ms
秒   → pysubs2: int(s * 1000)
例: 2.5秒 = 2500 ms
```

## 完整工作流 (用户提供视频+文案)

### Step 1: 获取并检查视频
```bash
# 检查视频信息
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height \
    -of json input.mp4
```

### Step 2: 转写获取时间戳
```bash
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" transcribe input.mp4 -o transcript.json
```

### Step 3: 分析转写结果
查看 `transcript.json` 中的 `segments[].text` 和 `segments[].words[].start/end`。
确认每句话在视频中的具体时间位置。

### Step 4: 比对文案，确定保留片段
如果文案与原片台词一致 → 自动对齐。
如果文案重写了内容 → 手动指定起止时间。

### Step 5: 执行管线
```bash
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" pipeline input.mp4 \
    --script script.txt --output final.mp4
```

## 常见问题

### 转写好慢
- 首次运行会下载模型（~3GB large-v3），后续缓存
- 用 `--model tiny`（快速测试）或 `--medium`（平衡）
- 音频过长时先降采样: `ffmpeg -i input.mp4 -vn -acodec pcm_s16le -ar 16000 audio.wav`

### faster-whisper CUDA 崩溃 (cublas64_12.dll not found)
Windows 无 CUDA 环境调用 `transcribe` 会报错:
```
RuntimeError: Library cublas64_12.dll is not found or cannot be loaded
```
原因: `WhisperModel(..., device='auto')` 尝试加载 CUDA 失败。
解决办法: 用 Python API 直接指定 CPU:
```python
from faster_whisper import WhisperModel
model = WhisperModel('tiny', device='cpu', compute_type='float32')
segments, info = model.transcribe('input.mp4', language='zh')
for seg in segments:
    print(f"[{seg.start:.2f}->{seg.end:.2f}] {seg.text}")
```
注意: video_pipeline.py 的 `transcribe` 子命令的 `--device cpu` 参数可能被 `device='auto'` 覆盖。遇到此问题直接用上面的 Python 代码替代。

### 文案对齐不准
- 阈值调低: `--threshold 0.3`
- 检查 script.txt 是否每行一句
- 手动编辑 timeline.json 中的 start/end

### 字幕文字超出画面 / 字号太大
- `--fontsize 32-36` 调小字号（推荐 34，显眼但不遮挡画面）
- 手动拆分长句
- 配套调整 marginv（推荐 30-40）使字幕贴近底部

### 字幕来源：用 ASR 转写文本，不要直接搬运脚本
**这条很重要**：当用户提供"脚本/文案"时，字幕文本应当来自 faster-whisper 的语音识别结果，
而不是直接复制脚本原文。脚本是拍摄/表演的剧本，实际对话可能不同。

错误做法（用户会纠正）：
```python
# 直接把脚本台词当作字幕文本
add_sub(0, 5, "甲：唉，手小就是难受")  # ← 剧本原文
```

正确做法：
```python
# Step 1: 先用 ASR 转写实际语音
from faster_whisper import WhisperModel
model = WhisperModel("base", device="cpu", compute_type="float32")
segments, info = model.transcribe("clip.mp4", language="zh", beam_size=5)

# Step 2: 用转写结果的 timing 和 text 生成字幕
for seg in segments:
    add_sub(seg.start, seg.end, seg.text.strip())
```

如果 ASR 质量较差（中文 noisy 环境），可以轻度清洗常见错词（数标→鼠标、ROD→ROG），
但保留实际说话内容的结构和语气，不要替换为剧本原文。

### 字幕字号与位置规范（ASS 样式）
用户对字幕大小和位置敏感，推荐以下缺省样式：

```python
style = pysubs2.SSAStyle(
    fontname="Microsoft YaHei",
    fontsize=34,             # 显眼但不遮挡画面（❌ 不要用 48+）
    primarycolor=ass_color("&H00FFFFFF"),
    outlinecolor=ass_color("&H00000000"),
    backcolor=ass_color("&H40000000"),   # 半透明黑底，提高可读性
    bold=False,              # 非粗体，降低视觉压迫
    alignment=2,             # 底部居中
    outline=2, shadow=1,
    marginl=60, marginr=60, marginv=35,  # 靠近底部，不遮挡画面
    encoding=1,
)
```

关键参数说明：
- **fontsize**: 32-36 为推荐区间。48+ 会遮挡过多画面，用户会抱怨"字幕太大"
- **marginv**: 底部边距 30-40，太大会浮在画面中间，太小会超出安全区
- **backcolor**: 半透明黑底 (&H40RRGGBB) 显著提高复杂背景下的可读性
- **bold**: False 更干净，True 适合投影/远距离观看

### 过渡文字（"一段时间过后"）
时间跳转提示用独立的 ASS style，居中显示：
```python
style_transition = pysubs2.SSAStyle(
    fontname="Microsoft YaHei",
    fontsize=38,
    alignment=8,            # 中央对齐
    marginv=280,            # 垂直居中
    bold=False,
    outline=2.5, shadow=1.5,
)
add_sub(93.5, 97.5, "~~~ 一段时间过后 ~~~", style="Transition")
```

### generate_subtitles 自动断句位置不当
`video_pipeline.py` 的 `generate_subtitles` 按字符数机械拆分（`len(text) // num_events`），
常把中文句子从中间断开（如"可市面上这\b些通用模具的鼠标"）。

**解决办法**: 手动创建字幕，用 `smart_split` 按标点断句:
```python
import re

def smart_split(text, max_chars=30):
    \"\"\"按标点符号智能断句，每段 ≤ max_chars 字符。\"\"\"
    if len(text) <= max_chars:
        return [text]
    for sep in [r'(?<=[：。！？；])', r'(?<=[，、])', r'(?<=[ ])', r'(?<=.)']:
        parts = [p for p in re.split(sep, text) if p.strip()]
        merged, cur = [], ""
        for p in parts:
            if len(cur) + len(p) <= max_chars:
                cur += p
            else:
                if cur: merged.append(cur)
                cur = p
        if cur: merged.append(cur)
        if all(len(c) <= max_chars * 1.5 for c in merged):
            return merged
    return [text[i:i+max_chars] for i in range(0, len(text), max_chars)]

# 然后用每段的时长均分:
parts = smart_split("甲：唉，手小就是难受，打个游戏手连鼠标都握不紧，得扣住打，累死了。")
dur_per_part = clip_duration / len(parts)
for i, part in enumerate(parts):
    st = clip_start + i * dur_per_part
    et = st + dur_per_part
    add_sub(st, et, part)
```

### 多片段 + 脚本字幕的手动剪辑
当用户提供多个独立视频片段 + 脚本文案（非单视频自动对齐）时，管线不支持多输入。
推荐手动流程:

1. 预览各片段，按剧情排序
2. 预处理方向不一致的片段（竖屏→横屏 scale+pad）
3. 用 ffmpeg concat 合并所有片段（暂时无转场）
   ```bash
   (for f in clip1.mp4 clip2.mp4 ...; do echo "file '$PWD/$f'"; done) > list.txt
   ffmpeg -f concat -safe 0 -i list.txt -c copy merged.mp4
   ```
4. 手动创建 ASS 字幕（用 `smart_split` 按脚本逐句定位，按片段时长分配时间）
5. 用 `ffmpeg -vf "ass=subtitles.ass"` 烧录字幕
6. 可选: 用 `fade=t=in/fade=t=out` 添加淡入淡出

注意: ffmpeg concat 要求所有片段编码/分辨率一致。不一致时先用 `-c:v libx264` 统一转码。

### 视频没有声音
- 检查音轨: `ffprobe -v error -show_streams -select_streams a input.mp4`
- 原片可能是静音片段，需要从其他源补音频

### ffmpeg 烧录字幕报错 "Unable to parse original_size"
Windows 路径中的冒号（`C:\...`）被 ffmpeg 误解析为选项分隔符。
解决办法见 `references/ffmpeg-windows-paths.md`：用相对路径或转义冒号。

## 外部资源
- [ffmpeg 官方文档](https://ffmpeg.org/documentation.html)
- [faster-whisper GitHub](https://github.com/SYSTRAN/faster-whisper)
- [pysubs2 文档](https://github.com/tkarabela/pysubs2)
- [moviepy 文档](https://zulko.github.io/moviepy/)
