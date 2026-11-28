' hidden_launch.vbs -- console-free launcher for scheduled PowerShell scripts.
'
' powershell.exe -WindowStyle Hidden still allocates a console before hiding it,
' which can flash for ~100ms on an interactive desktop. wscript.exe is a windowed
' host: it allocates no console, and Run(..., 0, ...) starts the child hidden from
' the start, so nothing is ever painted.
'
' Use for tasks that must stay in the user's interactive session (anything reading
' window topology via user32). Tasks with no desktop dependency should instead run
' with LogonType S4U, which puts them outside the session entirely.
'
' Usage (Task Scheduler action), two forms:
'   Program:   wscript.exe
'   Arguments: //B //Nologo "<this file>" "<script.ps1>" [script args...]
'     -- first argument ends in .ps1: wrapped in a standard powershell -File call.
'   Arguments: //B //Nologo "<this file>" <program> [args...]
'     -- anything else: arguments are joined and run. The host strips quotes before
'        this script sees them, so any argument containing a space is re-quoted here
'        (a quoted path such as cmd /c "C:\a b\x.cmd" survives the round trip).
'
' Exit code of the child is propagated so Task Scheduler still reports failures.

Option Explicit

Dim shell, first, cmd, i

Function Q(s)
    If InStr(s, " ") > 0 Then
        Q = """" & s & """"
    Else
        Q = s
    End If
End Function

If WScript.Arguments.Count = 0 Then
    WScript.Quit 2
End If

first = WScript.Arguments(0)

If LCase(Right(first, 4)) = ".ps1" Then
    cmd = "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File """ & first & """"
Else
    cmd = Q(first)
End If

For i = 1 To WScript.Arguments.Count - 1
    cmd = cmd & " " & Q(WScript.Arguments(i))
Next

Set shell = CreateObject("WScript.Shell")
WScript.Quit shell.Run(cmd, 0, True)
