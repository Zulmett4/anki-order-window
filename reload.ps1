Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W2 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
}
"@
$p = Get-Process msedge -ErrorAction Stop | Where-Object { $_.MainWindowTitle -like '*dsh-anki*' } | Select-Object -First 1
if (-not $p) { Write-Output 'no window'; exit 1 }
[W2]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait('{F5}')
Write-Output 'reloaded'
