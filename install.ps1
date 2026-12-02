param([switch]$NoStartup, [switch]$NoPatch)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$startup = [Environment]::GetFolderPath('Startup')
$desktop = [Environment]::GetFolderPath('Desktop')
$shell = New-Object -ComObject WScript.Shell

function New-Shortcut {
  param([string]$Path, [string]$Target, [string]$Arguments = '', [string]$WorkDir = '', [string]$IconPath = '')
  $lnk = $shell.CreateShortcut($Path)
  $lnk.TargetPath = $Target
  if ($Arguments) { $lnk.Arguments = $Arguments }
  if ($WorkDir) { $lnk.WorkingDirectory = $WorkDir }
  if ($IconPath) { $lnk.IconLocation = $IconPath }
  $lnk.Save()
  Write-Output "shortcut: $Path"
}

$openCmd = Join-Path $root 'open.cmd'
$launchPs1 = Join-Path $root 'launch.ps1'
if (-not (Test-Path $openCmd)) { Write-Error "missing $openCmd"; exit 1 }

New-Shortcut -Path (Join-Path $desktop '知识点排序窗口.lnk') -Target 'C:\Windows\System32\cmd.exe' `
  -Arguments "/c `"$openCmd`"" -WorkDir $root -IconPath (Join-Path $env:WINDIR 'System32\shell32.dll')

if (-not $NoStartup) {
  New-Shortcut -Path (Join-Path $startup 'anki-order-window-server.lnk') `
    -Target 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' `
    -Arguments "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$launchPs1`" -ServerOnly" `
    -WorkDir $root
}

if (-not $NoPatch) {
  $node = Get-Command node -ErrorAction SilentlyContinue
  if ($node) {
    node (Join-Path $root 'patch-anki-ui.mjs')
  } else {
    Write-Output 'warn: node not found, skip Anki panel button patch'
  }
}

Write-Output 'done'
