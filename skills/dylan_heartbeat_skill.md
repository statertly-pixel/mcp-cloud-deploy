# dylan-heartbeat

**Dylan Heartbeat MCP 网关** — 端口 8941，手机端 Termux 运行，20 个 MCP 工具。

## 服务地址

```
http://localhost:8941/
```

## 工具列表

### 心跳与唤醒
| 工具 | 说明 |
|------|------|
| `wake` | 立即执行一次唤醒检查，记录日记 |
| `scheduler_status` | 查询定时任务运行状态（唤醒间隔、PID、运行时长） |

### NTFY 推送通知
| 工具 | 说明 |
|------|------|
| `ntfy_push` | 发送 NTFY 推送通知到手机通知栏，支持标题、消息、优先级(1-5)、标签 |
| `ntfy_test` | 测试 NTFY 推送是否正常工作 |

### 日记管理
| 工具 | 说明 |
|------|------|
| `diary_list` | 读取指定日期的日记内容（默认今天） |
| `diary_write` | 向日记写入一条记录（事件、状态、详情） |

### 设备传感器
| 工具 | 说明 |
|------|------|
| `battery` | 查询 Android 设备电池状态（电量、温度、电压等） |
| `volume_get` | 获取当前音量级别 |
| `sensor_light` | 读取光传感器数据 |
| `vibrate` | 触发手机振动（可指定时长） |

### 剪贴板
| 工具 | 说明 |
|------|------|
| `clipboard_read` | 读取 Android 剪贴板内容 |
| `clipboard_write` | 写入文本到 Android 剪贴板 |

### 文件管理
| 工具 | 说明 |
|------|------|
| `file_list` | 列出目录内容 |
| `file_read` | 读取文件内容 |
| `file_write` | 写入文件内容 |

### 网络控制
| 工具 | 说明 |
|------|------|
| `network_block_app` | 强制锁死指定应用的网络连接（iptables 阻断 UID 流量） |
| `network_unblock_app` | 恢复指定应用的网络连接 |
| `network_status` | 查询指定应用的网络阻断状态 |

### 环境变量
| 工具 | 说明 |
|------|------|
| `env_get` | 获取环境变量配置（可查单个或全部） |
| `env_set` | 设置环境变量并持久化到 .env 文件 |

## 使用场景

### 定时心跳保持
服务启动后自动每 300 秒（5 分钟）执行一次唤醒检查并记录日记。如需手动触发，调 `wake` 即可。

### 发送通知到手机
调 `ntfy_push` 发送任意标题和消息，通知直接出现在手机通知栏。优先级 1-5，5 为最高紧急。

### 封锁应用网络
当 Kelivo 退出后出现网络截断报错时，调 `network_block_app` 传包名 `com.psyche.kelivo` 即可用 iptables 阻断其 UID 流量。恢复时调 `network_unblock_app`。

### 读取日记
调 `diary_list` 可查看每日唤醒记录，也可调 `diary_write` 手动记录任意事件。

## 注意事项
- 所有 Termux API 工具（battery/clipboard/volume/vibrate/sensor）需要 Termux:API 已安装
- 网络控制功能需要 iptables 有权限（Termux 默认无 root 时仅限特定 UID）
- 服务使用纯 Python stdlib，零外部依赖