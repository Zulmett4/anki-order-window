param(
  [Parameter(Mandatory = $true)][string]$Repo,
  [string]$Token = $env:GITHUB_TOKEN,
  [string]$Proxy = '',
  [string]$Branch = 'main'
)
# 用法: .\push.ps1 -Repo https://github.com/<user>/anki-order-window -Token ghp_xxx [-Proxy http://127.0.0.1:7890]
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $root
try {
  if ($Proxy) {
    git config --local http.proxy $Proxy
    git config --local https.proxy $Proxy
  }
  git branch -M $Branch
  $remote = $Repo -replace '^https://', ''
  if ($Token) { $url = "https://x-access-token:$Token@$remote" } else { $url = "https://$remote" }
  if ((git remote) -contains 'origin') { git remote remove origin }
  git remote add origin $url
  git push -u origin $Branch
  git push origin --tags
  git remote set-url origin $Repo
  $zip = Join-Path $root 'dist\anki-order-window-1.0.0.zip'
  Write-Output "pushed: $Repo"
  if (Test-Path $zip) {
    Write-Output ("release asset: " + $zip)
    Write-Output ("sha256: " + (Get-FileHash $zip -Algorithm SHA256).Hash)
  }
} finally {
  Pop-Location
}
