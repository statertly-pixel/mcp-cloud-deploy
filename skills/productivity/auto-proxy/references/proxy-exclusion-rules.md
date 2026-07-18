# FlClash 直连排除规则

## 背景
部分应用通过 Clash 代理时会出现连接问题（游戏延迟高、网盘下载慢）。
这些规则强制不走代理，直接连接。

## 配置位置
规则位于 FlClash 配置文件的 `rules:` 列表**最前面**：
`C:\Users\state\AppData\Roaming\com.follow\clash\config.yaml`

Clash 规则从上到下匹配，优先命中即停止，所以自定义直连规则必须排在订阅规则前面。

## ⚠️ 注意事项
- **订阅刷新会覆盖自定义规则** — 每次在 FlClash GUI 中点「刷新订阅」后，这些规则可能丢失
- 丢失后只需说「加回排除规则」，我会重新写入
- 不要修改订阅规则列表本身，只加在它前面

---

## 🎮 育碧 (Ubisoft)

```yaml
# === 🎮 育碧/Uplay ===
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

**进程位置:** `C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\`

---

## 📦 百度网盘

```yaml
# === 📦 百度网盘 ===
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

**已有规则（来自订阅）:** `baidu.com`, `baidubcr.com`, `baidupcs.com`, `baidustatic.com`, `baidupan.com`

---

## 📎 夸克网盘

```yaml
# === 📎 夸克网盘 ===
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

**安装路径:** `C:\Users\state\AppData\Local\Programs\Quark\`

---

## 验证规则是否生效

```powershell
# 检查代理是否工作（不受排除影响）
curl -x http://127.0.0.1:7890 -s -o /dev/null -w "HTTP %{http_code}" https://www.gstatic.com/generate_204

# 检查排除规则是否在配置中
Select-String "ubisoft.com|quark.cn" "C:\Users\state\AppData\Roaming\com.follow\clash\config.yaml"
```
