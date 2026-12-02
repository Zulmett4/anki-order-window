$ErrorActionPreference = 'Stop'
$startup = [Environment]::GetFolderPath('Startup')
$desktop = [Environment]::GetFolderPath('Desktop')
$plugin = if ($env:DSH_ANKI_PLUGIN) { $env:DSH_ANKI_PLUGIN } else { Join-Path $env:USERPROFILE '.dsh\profiles\desktop\node_modules\@nanoshiki\dsh-anki' }
$client = Join-Path $plugin 'client.js'
$backup = "$client.orig"

foreach ($p in @((Join-Path $desktop '知识点排序窗口.lnk'), (Join-Path $startup 'anki-order-window-server.lnk'))) {
  if (Test-Path $p) { Remove-Item $p -Force; Write-Output "removed: $p" }
}

if (Test-Path $backup) {
  Copy-Item $backup $client -Force
  Write-Output "restored Anki client: $client"
}

$py = Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq (Join-Path $plugin 'runtime\python.exe') }
foreach ($p in $py) {
  $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$($p.Id)").CommandLine
  if ($cmd -like '*anki-order-window*server.py*') { Stop-Process -Id $p.Id -Force; Write-Output "stopped server: $($p.Id)" }
}

Write-Output 'done'
