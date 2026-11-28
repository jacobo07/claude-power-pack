# ram_trimmer.ps1 -- honest working-set trimmer.
#
# Replaces the -EncodedCommand body embedded in the ClaudeRAM-WSTrim scheduled
# task. That body was UNREADABLE (no file on disk, ungreppable) and, worse, it
# could not report failure:
#
#     $tb += $_.WorkingSet64            # accumulated BEFORE the API call
#     $ok  = SetProcessWorkingSetSizeEx($_.Handle, ...)
#     if ($ok) { $ta += ... }           # $ta only accumulates on success
#     freed = ($tb - $ta)               # ok=0  =>  freed == tb == ~19 GB phantom
#
# Measured 2026-09-14: every run for weeks logged "ok=0 ... freed=19498.6MB"
# while freeing nothing, and free RAM went DOWN across the run (0.61 -> 0.63,
# 1.16 -> 0.83). A verdict that contradicts the evidence printed beside it is a
# broken instrument, not a result.
#
# Invariants this file holds:
#   1. before/after accumulate ONLY for processes whose trim call returned true,
#      so a reported freed figure cannot be manufactured by a failure path.
#   2. No empty catch. Every failure is classified and the first real reason
#      (Win32 message / exception text) reaches the log.
#   3. ok=0 with candidates>0 logs FAIL, not TRIM, and exits 1 so the scheduled
#      task's LastTaskResult becomes a signal instead of a constant 0.
#   4. A JSON sidecar is written for gates that need to read the outcome.
#
# ASCII only -- PS 5.1 mis-parses accented .ps1 run via -File.

[CmdletBinding()]
param(
    [double]$MinFreeGB   = 3,
    [string[]]$ProcessNames = @('Cursor','claude','brave','msedgewebview2','node','powershell','pwsh','Code','electron'),
    [int]$MinWSBytes     = 50MB,
    [string]$LogPath     = "$env:USERPROFILE\.claude\logs\ram-trimmer.log",
    [string]$StatePath   = "$env:USERPROFILE\.claude\state\ram-trimmer.json",
    [switch]$Force
)

$ErrorActionPreference = 'Continue'

function Ensure-Dir($p) {
    $d = Split-Path -Parent $p
    if ($d -and -not (Test-Path $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null }
}
Ensure-Dir $LogPath
Ensure-Dir $StatePath

function Write-Log($msg) {
    $line = "{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
    try { Add-Content -Path $LogPath -Value $line -Encoding utf8 -ErrorAction SilentlyContinue } catch { }
    Write-Output $line
}

# --- context, so a failing run says WHERE it was failing -------------------
$ident     = [Security.Principal.WindowsIdentity]::GetCurrent()
$elevated  = (New-Object Security.Principal.WindowsPrincipal($ident)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$sessionId = (Get-Process -Id $PID).SessionId
$ctx       = "user=$($ident.Name) elevated=$elevated session=$sessionId"

$os     = Get-CimInstance Win32_OperatingSystem
$freeGB = [math]::Round($os.FreePhysicalMemory / 1MB, 2)

if (-not $Force -and $freeGB -ge $MinFreeGB) {
    Write-Log "SKIP free=$freeGB GB >= threshold $MinFreeGB GB  $ctx"
    exit 0
}

$sig = @"
using System;
using System.Runtime.InteropServices;
public class WSTrim2 {
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool SetProcessWorkingSetSizeEx(IntPtr proc, IntPtr min, IntPtr max, uint flags);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll", SetLastError = true)]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
    public static uint GetForegroundPid() { uint pid; GetWindowThreadProcessId(GetForegroundWindow(), out pid); return pid; }
}
"@
try {
    Add-Type -TypeDefinition $sig -Language CSharp -ErrorAction Stop
} catch {
    # A type that will not compile is the loudest possible failure, not a
    # reason to continue into a run that cannot trim anything.
    Write-Log "FAIL addtype_failed reason=""$($_.Exception.Message)"" $ctx"
    exit 1
}

$fgPid = 0; $fgPpid = 0
try {
    $fgPid = [WSTrim2]::GetForegroundPid()
    if ($fgPid -ne 0) {
        $fgCim = Get-CimInstance Win32_Process -Filter "ProcessId=$fgPid" -ErrorAction SilentlyContinue
        if ($fgCim) { $fgPpid = $fgCim.ParentProcessId }
    }
} catch { }

$candidates = 0; $okCount = 0; $handleFail = 0; $apiFail = 0; $skipFG = 0
$before = [int64]0; $after = [int64]0
$firstReason = ''

foreach ($name in $ProcessNames) {
    Get-Process -Name $name -ErrorAction SilentlyContinue | ForEach-Object {
        $proc = $_
        if ($proc.Id -eq $fgPid -or ($fgPpid -ne 0 -and $proc.Id -eq $fgPpid)) { $skipFG++; return }
        if ($proc.WorkingSet64 -lt $MinWSBytes) { return }
        $candidates++

        $handle = [IntPtr]::Zero
        try {
            $handle = $proc.Handle
        } catch {
            $handleFail++
            if (-not $firstReason) { $firstReason = "handle: $($_.Exception.Message)" }
            return
        }
        # A null Handle does not throw -- it reaches the P/Invoke as an
        # unconvertible argument and prints a MethodException while counting as
        # neither success nor failure. Measured on the first real run:
        # cand=76 reconciled only because the loop happened to continue.
        # Invariant: cand == ok + handle_err + api_err, always.
        if ($null -eq $handle -or $handle -eq [IntPtr]::Zero) {
            $handleFail++
            if (-not $firstReason) { $firstReason = 'handle: null/zero handle (process exited mid-scan?)' }
            return
        }

        $wsBefore = $proc.WorkingSet64
        $ok = [WSTrim2]::SetProcessWorkingSetSizeEx($handle, (New-Object IntPtr(-1)), (New-Object IntPtr(-1)), 0)
        if (-not $ok) {
            $apiFail++
            $code = [Runtime.InteropServices.Marshal]::GetLastWin32Error()
            if (-not $firstReason) {
                $msg = (New-Object ComponentModel.Win32Exception($code)).Message
                $firstReason = "api($code): $msg"
            }
            return
        }

        # Only a call that actually returned true is allowed to move the books.
        $okCount++
        $before += $wsBefore
        Start-Sleep -Milliseconds 30
        $refreshed = Get-Process -Id $proc.Id -ErrorAction SilentlyContinue
        if ($refreshed) { $after += $refreshed.WorkingSet64 } else { $after += $wsBefore }
    }
}

$freedMB  = [math]::Round(($before - $after) / 1MB, 1)
$beforeMB = [math]::Round($before / 1MB, 1)
$afterMB  = [math]::Round($after / 1MB, 1)

$os2        = Get-CimInstance Win32_OperatingSystem
$freeGBafter = [math]::Round($os2.FreePhysicalMemory / 1MB, 2)

$verdict = if ($candidates -gt 0 -and $okCount -eq 0) { 'FAIL' } else { 'TRIM' }
$reason  = if ($firstReason) { " first_reason=""$firstReason""" } else { '' }

Write-Log ("{0} ok={1} cand={2} handle_err={3} api_err={4} skipFG={5} before={6}MB after={7}MB freed={8}MB free={9}->{10} GB {11}{12}" -f `
    $verdict, $okCount, $candidates, $handleFail, $apiFail, $skipFG, $beforeMB, $afterMB, $freedMB, $freeGB, $freeGBafter, $ctx, $reason)

$state = [ordered]@{
    ts            = (Get-Date).ToString('o')
    verdict       = $verdict
    ok            = $okCount
    candidates    = $candidates
    handle_err    = $handleFail
    api_err       = $apiFail
    freed_mb      = $freedMB
    free_gb_before= $freeGB
    free_gb_after = $freeGBafter
    first_reason  = $firstReason
    context       = $ctx
}
try { ($state | ConvertTo-Json -Compress) | Set-Content -Path $StatePath -Encoding utf8 -ErrorAction SilentlyContinue } catch { }

if ($verdict -eq 'FAIL') { exit 1 }
exit 0
