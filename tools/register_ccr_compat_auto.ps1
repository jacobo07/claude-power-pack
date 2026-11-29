<#
  register_ccr_compat_auto.ps1 -- install the daily Scheduled Task that runs tools/run_ccr_compat_auto.ps1
  (Owner D1, 2026-10-27: "a daily scheduled task, registered by the Owner").

  Why a task and not a hook: a SessionStart hook runs on every session start and needs a registration under HR-001; this
  runs once a day where it costs the interactive flow nothing. StartWhenAvailable catches a laptop that was off at the hour.

  The task launches through tools/hidden_launch.vbs under wscript.exe (no console window at all; PowerShell -WindowStyle
  Hidden still allocates one). The wscript switches are built from [char]47 so no literal double-slash sits in the file.

  Idempotent: re-running replaces the task. Reversible: -Unregister removes it. Current user, no admin.
  Kill switch without touching the task: create ~/.claude/ccr/COMPAT_AUTO_OFF (or set CCR_COMPAT_AUTO=0).

  Usage:
    powershell -NoProfile -ExecutionPolicy Bypass -File tools/register_ccr_compat_auto.ps1
    powershell ... tools/register_ccr_compat_auto.ps1 -At 09:30
    powershell ... tools/register_ccr_compat_auto.ps1 -Unregister
#>
[CmdletBinding()]
param(
  [string]$TaskName = "PP-CCRCompatAuto",
  [string]$At = "09:30",
  # Hourly (Owner "GO AUTOCOMPAT", 2026-11-29): a daily run left every host update shadowed for up to 24 h; `check` is free
  # and a COVERED host exits before writing anything, so an hourly run costs one `claude --version` when nothing changed.
  [switch]$Hourly,
  [switch]$Unregister
)
$ErrorActionPreference = "Stop"

if ($Unregister) {
  try { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop; Write-Output "Unregistered: $TaskName" }
  catch { Write-Output ("Task not present or could not unregister: " + $_.Exception.Message) }
  return
}

$wrapper = Join-Path $PSScriptRoot "run_ccr_compat_auto.ps1"
if (-not (Test-Path $wrapper)) { throw "wrapper not found: $wrapper" }
$vbs = Join-Path $env:USERPROFILE ".claude\skills\claude-power-pack\tools\hidden_launch.vbs"
if (-not (Test-Path $vbs)) { throw "launcher not found: $vbs" }

$sl = [string][char]47
$batch = $sl + $sl + "B"
$nologo = $sl + $sl + "Nologo"
$action = New-ScheduledTaskAction -Execute "wscript.exe" `
  -Argument ($batch + " " + $nologo + ' "' + $vbs + '" "' + $wrapper + '"') `
  -WorkingDirectory (Split-Path -Parent $PSScriptRoot)

if ($Hourly) {
  $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Hours 1)
} else {
  $trigger = New-ScheduledTaskTrigger -Daily -At $At
}
$principal = New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 2) -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger `
  -Principal $principal -Settings $settings -Force `
  -Description "CCR compat auto: if the Claude Code host version is not in COMPAT, reprobe it (goal ccr pays), widen, gate, release, verify, roll back on any red step. Log: ~/.claude/state/ccr-compat-auto.log. Off: ~/.claude/ccr/COMPAT_AUTO_OFF." | Out-Null

$t = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
$when = if ($Hourly) { "hourly" } else { "daily at " + $At }
if ($t) { Write-Output ("Registered: $TaskName  state=" + $t.State + "  " + $when + "  wrapper=" + $wrapper) }
else { throw "registration verify failed" }
