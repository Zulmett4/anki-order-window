param([int]$Port = 8765, [switch]$ServerOnly)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$plugin = if ($env:DSH_ANKI_PLUGIN) { $env:DSH_ANKI_PLUGIN } else { Join-Path $env:USERPROFILE '.dsh\profiles\desktop\node_modules\@nanoshiki\dsh-anki' }
$py = Join-Path $plugin 'runtime\python.exe'
if (-not (Test-Path $py)) { Write-Error "Anki runtime not found: $py"; exit 1 }

function Test-Port {
  param([int]$p)
  $c = New-Object Net.Sockets.TcpClient
  try { $c.Connect('127.0.0.1', $p); $c.Close(); return $true } catch { return $false }
}

if (-not (Test-Port $Port)) {
  Start-Process -FilePath $py -ArgumentList @((Join-Path $root 'server.py'), '--port', "$Port") `
    -WorkingDirectory $root -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $root 'server.log') `
    -RedirectStandardError (Join-Path $root 'server.err.log')
  for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Milliseconds 200
    if (Test-Port $Port) { break }
  }
}

if ($ServerOnly) { Write-Output "server on $Port"; exit 0 }

$url = "http://127.0.0.1:$Port/"
$edge = 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
if (-not (Test-Path $edge)) { $edge = 'C:\Program Files\Microsoft\Edge\Application\msedge.exe' }
if (Test-Path $edge) {
  Start-Process -FilePath $edge -ArgumentList @("--app=$url", '--window-size=1000,780')
} else {
  Start-Process $url
}
