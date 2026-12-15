# R14 guarded Windows co-package: preserved 3DX runtime + Electron GUI.
# No automatic Python, Node or global tool installation; no secrets embedded.
param([ValidateSet("check","portable","setup","all")][string]$Action="all", [switch]$ApproveOriginalBuild)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $PSScriptRoot
$electron=Join-Path $root "electron-ui"
Set-Location $root
function Require([string]$name) {
  if (-not (Get-Command $name -ErrorAction SilentlyContinue)) {
    throw "Required command missing: $name. Install explicitly before build."
  }
}
Require node
Require npm
Require powershell.exe
if (-not (Test-Path "electron-ui/node_modules/electron")) {
  throw "Electron dependencies missing: run npm install in electron-ui after approval."
}
if (-not (Test-Path "electron-ui/node_modules/electron-builder")) {
  throw "electron-builder missing: run npm install in electron-ui after approval."
}
Push-Location $electron
try {
  & npm run check
  if ($LASTEXITCODE -ne 0) { throw "Electron JS syntax failed" }
  & npm test
  if ($LASTEXITCODE -ne 0) { throw "Electron security contracts failed" }
} finally { Pop-Location }
if ($Action -eq "check") {
  Write-Host "Source checks passed; no EXE/Setup built."
  exit 0
}
# Never leak optional original-builder Last.fm environment keys into distributed files.
if ($env:LASTFM_API_KEY -or $env:LASTFM_API_SECRET) {
  throw "Build blocked: remove LASTFM_API_* from this build session. Secrets must never be embedded."
}
if (Test-Path (Join-Path $root "radiostreamer/_keys.py")) {
  throw "Build blocked: existing private _keys.py detected. Do not copy secrets into releases."
}
# Refuse stale EXEs/checksums rather than deleting or silently reusing artifacts.
$out=Join-Path $electron "dist-r14"
if ((Test-Path (Join-Path $out "SHA256SUMS.txt")) -or
    (Get-ChildItem $out -Filter "*.exe" -File -ErrorAction SilentlyContinue)) {
  throw "Existing R14 artifacts detected. Archive the output directory before rebuilding."
}
Write-Host "Original 3DX build creates/updates venv, downloads FFmpeg/yt-dlp and may install build packages."
if (-not $ApproveOriginalBuild) {
  $reply=Read-Host "Use preserved 3DX build/build.ps1 now? [J/N]"
  if ($reply -ne "J") { throw "Build cancelled; no runtime installation started" }
}
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root "build/build.ps1") -NoZip -NoStandalone
if ($LASTEXITCODE -ne 0) { throw "Preserved 3DX build failed" }
$engine=Join-Path $root "dist/3DX Radio Streamer/3DX Radio Streamer.exe"
if (-not (Test-Path $engine)) { throw "Original engine EXE not found: $engine" }
$source=Join-Path $root "dist/3DX Radio Streamer"
foreach($required in @("3DX Radio Streamer.exe","LICENSE","THIRD-PARTY-NOTICES.md")) {
  if (-not (Test-Path (Join-Path $source $required))) { throw "Missing runtime file: $required" }
}
Push-Location $electron
try {
  if ($Action -eq "portable") { & npx --no-install electron-builder --config builder-r14.json --win portable --x64 }
  elseif ($Action -eq "setup") { & npx --no-install electron-builder --config builder-r14.json --win nsis --x64 }
  else { & npm run build:windows-r14 }
  if ($LASTEXITCODE -ne 0) { throw "Electron R14 builder failed" }
  $version=(Get-Content (Join-Path $electron "package.json") -Raw | ConvertFrom-Json).version
  $targets=switch ($Action) {
    "portable" { "PORTABLE" }
    "setup" { "SETUP" }
    "all" { "PORTABLE"; "SETUP" }
  }
  $artifacts=@(foreach ($target in $targets) {
    $expected=Join-Path $out "666StreamTranscoder-R14-CANDIDATE-$target-$version-x64.exe"
    if (-not (Test-Path $expected -PathType Leaf)) { throw "Missing requested R14 artifact: $target" }
    $item=Get-Item $expected
    if ($item.Length -le 0) { throw "Empty R14 artifact: $target" }
    $item
  })
  $list=$artifacts | ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(),$_.Name }
  [IO.File]::WriteAllText((Join-Path $out "SHA256SUMS.txt"),(($list -join "`n")+"`n"))
  Write-Host "R14 candidate built. Windows host, routing, GO LIVE, SKIP acceptance still OPEN."
} finally { Pop-Location }
