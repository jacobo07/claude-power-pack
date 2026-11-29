<#
  run_ccr_compat_auto.ps1 -- one unattended `ccr_compat_gate.py auto` run (spec vault/specs/ccr-compat-gate.md, item 7).

  Runs from the tree this script lives in: that tree must hold the CCR line (branch ccr/next-gex44) because `auto` finds the
  release source by discovery but the gate itself is loaded from here. Appends one block per run to
  ~/.claude/state/ccr-compat-auto.log: the exit code and the pipeline's JSON (state COVERED = nothing to do).
  Exit codes pass through: 0 COVERED or RELEASED, 1 stopped (reason in the log), 2 a step failed after the release and
  the previous release was restored.

  Output goes through a temp file written by cmd.exe: PowerShell 5.1 wraps a native program's stderr in an ErrorRecord,
  which would hide a Python traceback exactly when it matters.
#>
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
$py = "C:\Users\User\AppData\Local\Programs\Python\Python312\python.exe"
if (-not (Test-Path $py)) {
  $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
  if ($null -eq $cmd) { exit 127 }
  $py = $cmd.Source
}
$gate = Join-Path $repo "tools\ccr_compat_gate.py"
$log = Join-Path $env:USERPROFILE ".claude\state\ccr-compat-auto.log"
$tmp = [System.IO.Path]::GetTempFileName()
Set-Location $repo
cmd.exe /c ('""' + $py + '" -I "' + $gate + '" auto > "' + $tmp + '" 2>&1"')
$rc = $LASTEXITCODE
$body = [System.IO.File]::ReadAllText($tmp).TrimEnd()
$head = "[{0}] rc={1} tree={2}" -f (Get-Date -Format "yyyy-MM-ddTHH:mm:ss"), $rc, $repo
[System.IO.File]::AppendAllText($log, $head + "`r`n" + $body + "`r`n", (New-Object System.Text.UTF8Encoding($false)))
[System.IO.File]::Delete($tmp)
exit $rc
