# FlClash 配置参考

> 用户: Statertly (郭一迪)
> 代理: 野鲨云 (Yeshayun)
> 最后更新: 2026-06-21

## 订阅信息

| 项目 | 值 |
|------|-----|
| 订阅 URL | `https://45.137.180.144/L?ZG93bmxvYWRDb25maWcuanMvZTRjZjQ2ODUyNzVjOTNmMzFhZDkxNTdiYTJkNDM5YTA/dGltZXN0YW1wPTExODg=` |
| 解析路径 | `downloadConfig.js/e4cf4685275c93f31ad9157ba2d439a0?timestamp=1188` |
| 访问 UA | `ClashMeta/1.18` (非此 UA 返回 403) |
| 服务器基址 | `fireduocc.com` |
| 用户 UUID | `c41e7796-48e4-4c58-aa1c-7bb121a5c4eb` |
| 配置大小 | ~11,360 行 (混合结构) |

## 配置结构

config.yaml = 基础配置 (~100 行) + 订阅内容 (~11200 行)

- **基础配置**: 端口(mixed-port:7890)、模式、DNS 等
- **订阅内容**: proxies / proxy-groups / rules 三大段
- **rules 位置**: 约第 2313 行
- **注意**: 订阅刷新生效时，使用 `downloadConfig.js` 拉取完整配置替换，手动添加的规则可能会被清掉

## 直连排除规则 (手动注入)

### 🎮 育碧 (Ubisoft)
```yaml
- "DOMAIN-SUFFIX,ubisoft.com,🎯 全球直连"
- "DOMAIN-SUFFIX,ubi.com,🎯 全球直连"
- "DOMAIN-SUFFIX,uplay.com,🎯 全球直连"
- "DOMAIN-SUFFIX,ubisoftconnect.com,🎯 全球直连"
- "DOMAIN-SUFFIX,ubisoft.cdn.akamaihd.net,🎯 全球直连"
- "DOMAIN-SUFFIX,ubisoft-uplay.akamaihd.net,🎯 全球直连"
- "DOMAIN-SUFFIX,ubisoft.ubi.com,🎯 全球直连"
- "DOMAIN-SUFFIX,ubisoft.com.cdn.akamaihd.net,🎯 全球直连"
- "DOMAIN-SUFFIX,ac-ubisoft.com,🎯 全球直连"
- "PROCESS-NAME,UbisoftConnect.exe,🎯 全球直连"
- "PROCESS-NAME,upc.exe,🎯 全球直连"
- "PROCESS-NAME,UbisoftGameLauncher.exe,🎯 全球直连"
- "PROCESS-NAME,UbisoftGameLauncherCore.exe,🎯 全球直连"
```

### 📦 百度网盘
```yaml
- "DOMAIN-SUFFIX,pan.baidu.com,🎯 全球直连"
- "DOMAIN-SUFFIX,pcs.baidu.com,🎯 全球直连"
- "DOMAIN-SUFFIX,d.pcs.baidu.com,🎯 全球直连"
- "DOMAIN-SUFFIX,c.baidu.com,🎯 全球直连"
- "DOMAIN-SUFFIX,baidunetdisk.com,🎯 全球直连"
- "DOMAIN-SUFFIX,baidunetdiskup.com,🎯 全球直连"
- "DOMAIN-SUFFIX,baiduwp.com,🎯 全球直连"
- "DOMAIN-SUFFIX,baiduwp.net,🎯 全球直连"
- "DOMAIN-SUFFIX,baidupcdn.com,🎯 全球直连"
- "PROCESS-NAME,baidunetdisk.exe,🎯 全球直连"
- "PROCESS-NAME,BaiduNetdisk.exe,🎯 全球直连"
```
*已有订阅自带规则: baidu.com, baidubcr.com, baidupcs.com, baidustatic.com, baidupan.com*

### 📎 夸克网盘
```yaml
- "DOMAIN-SUFFIX,quark.cn,🎯 全球直连"
- "DOMAIN-SUFFIX,pan.quark.cn,🎯 全球直连"
- "DOMAIN-SUFFIX,drive-quark.quark.cn,🎯 全球直连"
- "DOMAIN-SUFFIX,down.quark.cn,🎯 全球直连"
- "DOMAIN-SUFFIX,quarkcdn.cn,🎯 全球直连"
- "DOMAIN-SUFFIX,quark.cn.cdn,🎯 全球直连"
- "DOMAIN-SUFFIX,uc.cn,🎯 全球直连"
- "DOMAIN-SUFFIX,pc.uc.cn,🎯 全球直连"
- "DOMAIN-SUFFIX,smartshell.cn,🎯 全球直连"
- "PROCESS-NAME,Quark.exe,🎯 全球直连"
- "PROCESS-NAME,quark-clouddrive.exe,🎯 全球直连"
```

## 进程架构

| 进程 | 角色 |
|------|------|
| `FlClash.exe` | Flutter GUI 主进程 (系统托盘) |
| `FlClashCore.exe` | Clash Meta 内核 (实际管理代理流量) |
| `FlClashHelperService.exe` | 辅助服务 (系统级) |

## 开机自启与代理安全

### 启动项
```
%AppData%\Microsoft\Windows\Start Menu\Programs\Startup\
├── FlClash-SafeStart.vbs    ← 先重置代理，再启动 FlClash
└── Hermes Desktop.lnk       ← Hermes 客户端（最小化）
```

### 代理滞留防护（FlClash-SafeStart.vbs）
防止关机忘关 FlClash 导致 `ProxyEnable=1` 残留在注册表，重启后断网。

**原理**：VBS 脚本在开机时首先强制写入 `ProxyEnable=0`（注册表），再启动 FlClash。FlClash 起来后如果需要系统代理会自行恢复，网络不会因为代理残留而卡住。

```vbscript
' FlClash-SafeStart.vbs — 安全启动器
Set WshShell = CreateObject("WScript.Shell")
' 强制关闭系统代理
WshShell.RegWrite "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings\ProxyEnable", 0, "REG_DWORD"
WScript.Sleep 1000
' 静默启动 FlClash（最小化到托盘）
WshShell.Run """C:\Program Files\FlClash\FlClash.exe""", 7, False
```

### 位置
- `%AppData%\Microsoft\Windows\Start Menu\Programs\Startup\FlClash.lnk`

(旧快捷键已删除，替换为 VBS 脚本)
