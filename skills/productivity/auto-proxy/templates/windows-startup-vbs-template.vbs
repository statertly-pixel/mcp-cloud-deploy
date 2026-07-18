' {{SKILL_NAME}} 开机自启脚本模板
' 在后台静默启动 {{PROCESS_NAME}}
'
' 用法:
'   1. 替换 {{SKILL_NAME}} 和 {{PROCESS_NAME}}
'   2. 放入 Startup 文件夹
'      C:\Users\state\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\
'   3. 调整 WScript.Sleep 毫秒数控制启动延迟
'
' 窗口模式参数:
'   0 = 隐藏窗口 (完全不显示)
'   7 = 最小化 (任务栏可见)
'   1 = 正常窗口

Set WshShell = CreateObject("WScript.Shell")

' 等待系统就绪
WScript.Sleep 5000

' 静默启动
WshShell.Run "{{COMMAND_LINE}}", 0, False
