# Scheduled-task wrapper for the KobiiCraft network health daemon.
#
# The task used to run `cmd.exe /c python ... >> daemon.log`, which paints a
# console window on the interactive desktop every 5 minutes. This wrapper exists
# so the task can be launched through tools/hidden_launch.vbs, which only knows
# how to start a .ps1 -- the redirect that forced the shell now lives here.
#
# Exit code is propagated so Task Scheduler still reports a real failure.

$ErrorActionPreference = 'Stop'

$python = 'C:\Users\User\AppData\Local\Programs\Python\Python312\python.exe'
$daemon = 'C:\Users\User\Desktop\Cursor Projects\Minecraft Projects\KobiiCraft Workspace\KobiiCraft Core Files\scripts\agents\network_health_daemon_v2.py'
$log    = 'C:\Users\User\Desktop\Cursor Projects\Minecraft Projects\KobiiCraft Workspace\KobiiCraft Core Files\vault\metrics\daemon.log'

if (-not (Test-Path $python)) { exit 3 }
if (-not (Test-Path $daemon)) { exit 4 }

$env:PYTHONIOENCODING = 'utf-8'
& $python $daemon --once *>&1 | Out-File -FilePath $log -Append -Encoding utf8
exit $LASTEXITCODE
