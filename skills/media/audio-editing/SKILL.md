---
name: audio-editing
description: "纯代码音频处理工作流 — ffmpeg 命令集 + Python (pydub/librosa) 用于视频后期音频"
version: 2.0.0
author: Vivica
tags: [audio, editing, 音频, ffmpeg, loudnorm, pydub, librosa, 混音]
---

# Audio Editing — 纯代码音频处理（视频后期方向）

## 概述

本 skill 聚焦于视频剪辑管线中的音频处理环节，全部通过 ffmpeg 命令行 + Python 库完成，无需 Audacity/Audition 等 GUI 软件。

## 适用场景

- 视频响度规范化 (LUFS)
- BGM 混音 + 自动 ducking
- 音频降噪
- 多音轨合并/替换
- 变速不变调
- 音量均衡

## 依赖

```bash
# Python
pip install pydub librosa numpy
# 系统
ffmpeg (需包含 loudnorm, sidechaincompress, aac 等)
```

## 一、ffmpeg 音频核心命令集

### 响度规范化 (重点)
```bash
# 单通快速（够用）
ffmpeg -i input.mp4 -af "loudnorm=I=-16:LRA=7:TP=-1.5" -c:v copy -c:a aac output.mp4

# 双通精确（先测量再应用 — 管线脚本自动做）
# Pass 1: 测量
ffmpeg -i input.mp4 -af "loudnorm=I=-16:LRA=7:TP=-1.5:print_format=json" -f null NUL
# 从输出中提取 measured_i, measured_lra, measured_tp, measured_thresh, target_offset
# Pass 2: 应用
ffmpeg -i input.mp4 -af "loudnorm=I=-16:LRA=7:TP=-1.5:\
    measured_I=-19.2:measured_LRA=4.8:measured_TP=-0.8:\
    measured_thresh=-29.5:offset=1.2:linear=true" \
    -c:v copy -c:a aac output.mp4
```

### 响度标准速查
| 用途 | 目标 LUFS | 容差 (LRA) | 真峰值 |
|------|-----------|-----------|--------|
| YouTube | -14 | 7 | -1 dBTP |
| 播客 | -16 | 7 | -1.5 dBTP |
| 广电 | -23 | 7 | -2 dBTP |
| 抖音/快手 | -14~-16 | 7 | -1 dBTP |
| Bilibili | -14 | 7 | -1 dBTP |

### BGM 混音 + Ducking
```bash
# 侧链压缩 ducking: BGM 在人声出现时自动降低
ffmpeg -i speech.mp4 -i bgm.mp3 \
    -filter_complex "\
        [1:a]volume=-20dB[bgm];\
        [0:a]asplit[audio][side];\
        [bgm][side]sidechaincompress=\
            threshold=-25dB:ratio=4:attack=10:release=500:makeup=0[bgm_ducked];\
        [audio][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2" \
    -c:v copy -c:a aac -b:a 192k -shortest output.mp4

# 参数说明:
#   threshold: 触发 ducking 的门限 (-25dB = 人声)
#   ratio: 压缩比 (4:1 = 每 4dB 输入变 1dB)
#   attack: 触发速度 (10ms = 快速响应)
#   release: 恢复速度 (500ms = 缓慢恢复，避免 pumping)
```

### 音轨替换
```bash
# 保留原视频画面，替换音频
ffmpeg -i video.mp4 -i new_audio.wav \
    -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 output.mp4

# 保留原视频+音频，追加额外音轨
ffmpeg -i video.mp4 -i extra_audio.wav \
    -c:v copy -c:a aac -map 0 -map 1:a output.mkv
```

### 提取音频
```bash
# WAV (无损，用于转写)
ffmpeg -i input.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 audio.wav

# AAC (有损，小体积)
ffmpeg -i input.mp4 -vn -acodec aac -b:a 128k audio.aac

# MP3
ffmpeg -i input.mp4 -vn -acodec libmp3lame -b:a 192k audio.mp3
```

### 降噪 (afftdn)
```bash
# 自动降噪 (ffmpeg 内置)
ffmpeg -i input.mp4 -af "afftdn=nf=-25" -c:v copy -c:a aac output.mp4

# 先采样噪声特征，再降噪
# Step 1: 提取噪声样本 (从纯噪音段)
ffmpeg -i input.mp4 -vn -ss 0 -t 1 -af "anoisesrc" noise_sample.wav
# Step 2: 降噪 (简化版 — 直接 afftdn 通常够用)
ffmpeg -i input.mp4 -af "afftdn=nr=12:nf=-20" -c:v copy -c:a aac output.mp4
```

### 音量调节
```bash
# 增益 +3dB
ffmpeg -i input.mp4 -af "volume=3dB" -c:v copy -c:a aac output.mp4

# 统一响度 (EBU R128)
ffmpeg -i input.mp4 -af "ebur128=peak=true" -f null NUL  # 测量
ffmpeg -i input.mp4 -af "volume=-2.5dB" ...               # 手动补偿
```

### 音频淡入/淡出
```bash
# 音频淡入 2s + 淡出 3s
ffmpeg -i input.mp4 -af "afade=t=in:ss=0:d=2,afade=t=out:st=10:d=3" \
    -c:v copy -c:a aac output.mp4
```

### 变速不变调
```bash
# 1.25x 加速 (atempo)
ffmpeg -i input.mp4 -filter_complex "\
    [0:v]setpts=PTS/1.25[v];\
    [0:a]atempo=1.25[a]" \
    -map "[v]" -map "[a]" output.mp4

# atempo 范围 0.5~2.0，超出需串联:
# 2.5x = atempo=2.0,atempo=1.25
ffmpeg -i input.mp4 -af "atempo=2.0,atempo=1.25" ...
```

## 二、pydub 音频处理

### 基本操作
```python
from pydub import AudioSegment

audio = AudioSegment.from_file("audio.mp3")
audio = AudioSegment.from_file("audio.wav", format="wav")

# 音量
audio = audio + 3       # +3 dB
audio = audio - 6       # -6 dB

# 裁剪
clip = audio[5000:15000]  # 5s → 15s

# 拼接
combined = clip1 + clip2 + clip3

# 淡入/淡出
audio = audio.fade_in(2000).fade_out(3000)

# 叠加混音
mixed = audio1.overlay(audio2, position=5000)  # 从5s开始叠加

# 导出
audio.export("output.mp3", format="mp3", bitrate="192k")

# 获取信息
print(f"Duration: {len(audio)/1000}s")
print(f"Channels: {audio.channels}")
print(f"Frame rate: {audio.frame_rate}")
```

### 音量测量
```python
from pydub import AudioSegment
import numpy as np

audio = AudioSegment.from_file("speech.mp3")
samples = np.array(audio.get_array_of_samples())
rms = np.sqrt(np.mean(samples**2))
db = 20 * np.log10(rms / 32768) if rms > 0 else -96
print(f"RMS: {rms:.1f}, Peak dB: {audio.max_dBFS:.1f}")
```

## 三、librosa 音频分析

### 节拍检测 (用于卡点剪辑)
```python
import librosa

y, sr = librosa.load("bgm.mp3")
tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
beat_times = librosa.frames_to_time(beats, sr=sr)
print(f"BPM: {tempo:.1f}")
print(f"Beat timestamps (s): {beat_times[:10]}")
```

### 语音检测 (VAD 辅助)
```python
import librosa
import numpy as np

y, sr = librosa.load("speech.wav")
# 检测有语音的帧 (基于能量)
frame_length = 2048
hop_length = 512
rms = librosa.feature.rms(y=y, frame_length=frame_length, hop_length=hop_length)[0]
threshold = 0.01 * np.max(rms)
speech_frames = rms > threshold
speech_times = librosa.frames_to_time(np.where(speech_frames)[0], sr=sr, hop_length=hop_length)
```

## 四、音频电平参考

### 数字音频电平
| 描述 | 峰值 dBFS | RMS dBFS | 响度 LUFS |
|------|----------|---------|-----------|
| 削波 | 0 | -3~0 | > -9 |
| 正常对白 | -6 ~ -3 | -18 ~ -12 | -23 ~ -16 |
| 背景音乐 (纯) | -3 ~ 0 | -12 ~ -6 | -14 ~ -10 |
| BGM (混音中) | -12 ~ -6 | -24 ~ -18 | -28 ~ -20 |
| 环境音/轻柔 | -20 ~ -12 | -30 ~ -24 | -35 ~ -25 |

### 视频混音配比参考
- 对白: -6 ~ -3 dBFS (主轨)
- BGM: -24 ~ -18 dBFS (比对白低 12-18dB)
- 音效: -12 ~ -6 dBFS (瞬时)
- 环境音: -20 ~ -15 dBFS

## 五、shell 辅助脚本

### 批量响度检测
```bash
for f in *.mp4; do
    lufs=$(ffmpeg -i "$f" -af "loudnorm=I=-16:print_format=json" -f null - 2>&1 | \
        grep -o '"input_i" : "[^"]*"' | cut -d'"' -f4)
    echo "$f: $lufs LUFS"
done
```

### 音频峰值检测
```bash
ffmpeg -i input.mp4 -af "volumedetect" -f null - 2>&1 | \
    grep -E "max_volume|mean_volume|max_peak"
```

### 无声音段落检测
```bash
ffmpeg -i input.mp4 -af "silencedetect=n=-30dB:d=1" -f null - 2>&1 | \
    grep -E "silence_start|silence_end"
```

## 常见问题

### BGM ducking 效果不自然
- 降低 ratio (2:1 更柔和)
- 增加 release (500→1000ms)
- 提高 threshold (-30dB 更敏感)

### 音频有爆音
- 检查录制电平（峰值 ≤ -3dBFS）
- 用 limiter: `-af "alimiter=limit=-1.5dB"`
- 导出前过 true peak limiter

### loudnorm 导致音量忽大忽小
- 务必使用双通模式
- 检查 measured 值是否准确
- 某些素材动态极大需用 compressor 预压缩

### 音频与视频不同步
- avoid: 多个复杂音频滤镜串联
- 用 `-aframes` 检查音频帧数是否匹配
- 变速时 setpts 与 atempo 比率必须一致
