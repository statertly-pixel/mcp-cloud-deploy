' FlClash 安全启动器
' 功能: 先重置系统代理设置，再启动 FlClash
' 防止关机忘关 FlClash 导致重启后代理滞留断网
'
' 用法:
'   放入 Startup 文件夹即可开机自动运行
'   或手动双击执行
'
' 原理:
'   1. 强制写入 ProxyEnable=0 (无论上次关机时 FlClash 是什么状态)
'   2. 等 1 秒确保注册表已写入
'   3. 静默启动 FlClash (最小化到托盘)
'   4. FlClash 启动后自行恢复系统代理管理

Set WshShell = CreateObject("WScript.Shell")

' 第一步：强制关闭系统代理（确保干净启动）
WshShell.RegWrite "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings\ProxyEnable", 0, "REG_DWORD"

' 第二步：稍等片刻再启动 FlClash（确保代理设置已写入）
WScript.Sleep 1000

' 第三步：静默启动 FlClash（最小化到托盘）
WshShell.Run """C:\Program Files\FlClash\FlClash.exe""", 7, False

' 第四步：FlClash 启动后会自动恢复系统代理设置
