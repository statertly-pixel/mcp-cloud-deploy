---
name: video-auto-edit
description: "AI驱动的端到端自动视频剪辑流程 — 用户给视频+文案，出成品，不经过任何本地软件"
version: 1.0.0
author: Vivica
tags: [video, auto-edit, pipeline, AI剪辑, ffmpeg, automation]
---

# Video Auto-Edit — AI 驱动的自动视频剪辑流程

## 概述

当用户说「发你一个视频和文案，帮我剪好」时的标准操作流程。

核心原则：**不经过任何本地 GUI 软件**（Premiere / 剪映 / DaVinci），全流程通过 ffmpeg + Python 脚本在后台完成。

## 工作流

### Phase 1: 接收素材
用户提供：
- 原始视频文件（MP4/MOV/MKV）
- 文案文本（TXT/DOCX/MD — 纯文本即可）
- 可选：背景音乐

### Phase 2: 分析（我的任务）
收到后我需要做：

```
1. 检查视频基本信息 (ffprobe)
2. 运行 faster-whisper 转写 → 获取 word-level 时间戳
3. 比对文案与转写结果 → 确定保留哪些片段
4. 如果文案与原文不一致 → 手动调整时间线
```

### Phase 3: 执行
使用 `video_pipeline.py` 执行管线。

## LLM 决策指南

### 何时自动对齐 vs 手动指定

| 情况 | 做法 |
|------|------|
| 文案是原片逐字稿 | 全自动 pipeline |
| 文案是精简版（删减部分内容） | 自动对齐后检查 timeline.json，手动删减不匹配的 seg |
| 文案完全重写 | 用 LLM 判断每句对应原片哪个时间点，手动构建 timeline.json |
| 文案比原片长（需补素材） | 标记需要补拍的片段，告诉用户 |

### 时间线编辑决策

面对`timeline.json`（cuts 数组）时：

- **冗余/口误片段** → 删除对应 cut，或缩短其 end-start 区间
- **节奏太慢** → 缩短每个 cut 的 duration（保留内容精华）
- **需要转场** → 相邻 cuts 之间加 transition_frames
- **重点内容** → 合并相邻 cuts 中的同主题内容

### 字幕风格选择

| 用途 | 建议设置 |
|------|---------|
| 横屏长视频 (bilibili/YouTube) | 微软雅黑 48px，底部，半透明背景 |
| 竖屏短视频 (抖音/小红书) | 微软雅黑 52px，底部+居中偏上（两行） |
| 双语字幕 | 上行中文 \N 下行英文，白字黄轮廓 |
| 无背景条 | 白字黑描边，alignment=2，outline=3 |

## 脚本参考

核心脚本路径：
```bash
# Git Bash
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py"

# Windows CMD
python3 "%LOCALAPPDATA%\hermes\scripts\video_pipeline.py"
```

### 全自动管线（文案=逐字稿）
```bash
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" pipeline input.mp4 \
    --script script.txt --output final.mp4
```

### 带 BGM 的管线
```bash
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" pipeline input.mp4 \
    --script script.txt --bgm background.mp3 --bgm-volume -18 \
    --output final.mp4
```

### 分步手动控制（精细调节）
```bash
# 1. 转写
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" transcribe input.mp4 \
    -o transcript.json

# 2. 对齐
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" align transcript.json \
    script.txt -o timeline.json

# 3. 检查并编辑 timeline.json（手动调 start/end）
# 4. 裁剪
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" cut input.mp4 \
    -t timeline.json -o clips/

# 5. 合并+转场
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" concat clips/ \
    --transition 15 -o concat.mp4

# 6. 字幕
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" subtitle timeline.json \
    -o subs.ass
ffmpeg -i concat.mp4 -vf "ass=subs.ass" -c:v libx264 -crf 18 -c:a copy subbed.mp4

# 7. 音频
python3 "$LOCALAPPDATA/hermes/scripts/video_pipeline.py" audio subbed.mp4 \
    --bgm music.mp3 --bgm-volume -20 -o final.mp4
```

## 输出质量控制

### 检查清单（交给用户前确认）
- [ ] 视频长度合理（对比文案朗读速度）
- [ ] 字幕无错别字
- [ ] 字幕时间轴同步
- [ ] 音频无爆音/削波
- [ ] 画面无黑帧
- [ ] 转场不突兀
- [ ] BGM 不盖过人声
- [ ] 编码正确（H.264，可在线播放）

### 快速质量检查命令
```bash
# 检查编码
ffprobe -v error -show_entries stream=codec_name,width,height:format=duration,size \
    -of json final.mp4

# 播放预览（无窗口 — 提取帧检查）
ffmpeg -i final.mp4 -vframes 1 -q:v 2 preview.jpg

# 检查音频峰值
ffmpeg -i final.mp4 -af "volumedetect" -f null /dev/null 2>&1 | grep -i "max_volume\|mean_volume"
```

## 相关技能
- `video-editing` — ffmpeg 命令速查和通用参考
- `subtitle-entry` — 字幕格式与 pysubs2 用法
- `audio-editing` — 音频处理细节
