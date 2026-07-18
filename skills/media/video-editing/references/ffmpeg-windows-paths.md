# ffmpeg Windows 路径处理

ffmpeg 的部分滤镜（尤其是 `ass`、`subtitles`、`movie`）将输入路径中的 `:` 解析为选项分隔符，导致 Windows 绝对路径（如 `C:\Users\...`）被错误截断。

## 症状

```
[Parsed_ass_0] Unable to parse "original_size" option value
  "/Users/state/file.ass" as image size
[fc#-1] Error applying option 'original_size' to filter 'ass': Invalid argument
```

## 原因

`ass=filename:options` 格式中，`C:` 被解析为 `filename`，`/Users/...` 被解析为 `original_size` 选项值。

## 解决方案

### 方案 A：相对路径（推荐）

```bash
cd /d/workspace
ffmpeg -i input.mp4 -vf "ass=subtitles.ass" -c:a copy output.mp4
```

### 方案 B：转义冒号

```bash
ffmpeg -i input.mp4 -vf "ass=C\\:/Users/state/subtitles.ass" -c:a copy output.mp4
```

### 方案 C：正斜杠 + 无盘符

如果视频和字幕在同一目录，用 `./` 前缀：

```bash
ffmpeg -i input.mp4 -vf "ass=./subtitles.ass" -c:a copy output.mp4
```

### 方案 D：输入文件也影响

不仅 `ass` 滤镜，以下滤镜也有同样问题：
- `subtitles=file.srt`
- `movie=file.mp4`
- `concat=file1|file2`

处理方法相同。

## 测试确认

```bash
# 会失败
ffmpeg -i C:/input.mp4 -vf "ass=C:/subs.ass" -f null -

# 会成功
cd C:/workspace
ffmpeg -i input.mp4 -vf "ass=subs.ass" -f null -
```
