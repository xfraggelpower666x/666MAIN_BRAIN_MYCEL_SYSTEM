# Nur lokale Entwickleraktionen. Keine Cloud-Publikation.
param([Parameter(Mandatory=$true)][ValidateSet('Check','Prepare','RunPython','RunElectron','BuildPortable','BuildSetup','BuildAll','Test','FFmpegSource','ElectronSource','Backup','InstallTools','Delta','Rollback')][string]$Action,[string]$InputPath)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$venv = Join-Path $root '.venv/Scripts/python.exe'
function Invoke-Checked([string]$exe,[string[]]$arguments) {
  & $exe @arguments
  if ($LASTEXITCODE -ne 0) { throw "$exe failed: $LASTEXITCODE" }
}
function Need([string]$name) {
  $cmd = Get-Command $name -ErrorAction SilentlyContinue
  if (-not $cmd) { throw "Fehlt: $name. Bitte kostenlose offizielle Windows-Version installieren und Control Center neu starten." }
  return $cmd.Source
}
function Prepare {
  if (-not (Test-Path $venv)) {
    if (Get-Command py.exe -ErrorAction SilentlyContinue) { Invoke-Checked 'py.exe' @('-3.11','-m','venv','.venv') }
    else { Invoke-Checked (Need 'python.exe') @('-m','venv','.venv') }
  }
  Invoke-Checked $venv @('-m','pip','install','-r','requirements-build.txt')
  Push-Location electron-ui
  try { Invoke-Checked (Need 'npm.cmd') @('install','--no-audit','--no-fund') } finally { Pop-Location }
  Invoke-Checked 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File','developer/RuntimeTools.ps1')
  Write-Host 'Python/Electron eingerichtet. FFmpeg separat pruefen; beim Paketbuild greift der vorhandene Tool-Bootstrap.'
}
function Check {
  foreach ($name in @('py.exe','python.exe','node.exe','npm.cmd','git.exe','ffmpeg.exe','bash.exe','nasm.exe','make.exe')) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if ($cmd) { Write-Host "$name : $($cmd.Source)" } else { Write-Host "$name : nicht im PATH" }
  }
  foreach ($path in @('.venv/Scripts/python.exe','electron-ui/node_modules/electron','electron-ui/node_modules/electron-builder','bin/ffmpeg.exe','bin/yt-dlp.exe')) { Write-Host "$path : $(Test-Path $path)" }
  if (Test-Path $venv) { Invoke-Checked $venv @('-m','pip','check') }
  $ff = if (Test-Path 'bin/ffmpeg.exe') { (Resolve-Path 'bin/ffmpeg.exe').Path } else { (Get-Command ffmpeg.exe -ErrorAction SilentlyContinue).Source }
  if ($ff) { Invoke-Checked $ff @('-version') }
}
function Build([string]$target) {
  if (-not (Test-Path $venv)) { throw 'Zuerst Abhaengigkeiten einrichten.' }
  if ($env:LASTFM_API_KEY -or $env:LASTFM_API_SECRET -or (Test-Path 'radiostreamer/_keys.py')) { throw 'Private Last.fm-Schluessel erkannt. Build blockiert.' }
  Invoke-Checked 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File','developer/RuntimeTools.ps1')
  $env:STREAMTRANSCODER_PACKAGE_SMOKE = $null
  $env:CSC_IDENTITY_AUTO_DISCOVERY = 'false'
  # Alte Ausgaben erhalten, bevor der vorhandene Builder sie neu erzeugt.
  $archive = Join-Path $root ('developer/backups/build-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
  foreach ($path in @('dist','electron-ui/dist-r14')) {
    if (Test-Path $path) {
      New-Item -ItemType Directory -Force $archive | Out-Null
      Move-Item -LiteralPath $path -Destination (Join-Path $archive ($path -replace '/','-'))
    }
  }
  Invoke-Checked 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File','build/R14_BUILD_WINDOWS.ps1','-Action',$target,'-ApproveOriginalBuild')
}
switch ($Action) {
 'Check' { Check }
 'InstallTools' {
    $winget = Need 'winget.exe'
    foreach ($id in @('Python.Python.3.11','OpenJS.NodeJS.LTS','Git.Git')) {
      Invoke-Checked $winget @('install','--id',$id,'--exact','--source','winget','--accept-package-agreements','--accept-source-agreements','--disable-interactivity')
    }
    Write-Host 'Control Center neu starten, damit PATH aktualisiert wird.'
 }
 'Delta' { Invoke-Checked 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File','developer/Delta.ps1','-Action','Apply','-InputPath',$InputPath) }
 'Rollback' { Invoke-Checked 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File','developer/Delta.ps1','-Action','Rollback','-InputPath',$InputPath) }
 'Prepare' { Prepare }
 'RunPython' { if (-not (Test-Path $venv)) { throw 'Zuerst Abhaengigkeiten einrichten.' }; Start-Process $venv -ArgumentList '666StreamTranscoder.py' -WorkingDirectory $root }
 'RunElectron' { if (-not (Test-Path 'electron-ui/node_modules/electron/dist/electron.exe')) { throw 'Zuerst Abhaengigkeiten einrichten.' }; Start-Process (Join-Path $root 'electron-ui/node_modules/electron/dist/electron.exe') -ArgumentList '.' -WorkingDirectory (Join-Path $root 'electron-ui') }
 'BuildPortable' { Build 'portable' }
 'BuildSetup' { Build 'setup' }
 'BuildAll' { Build 'all' }
 'Test' {
    foreach ($pattern in @('test_desktop_command.py','test_desktop_status.py','test_resin3_*.py','test_crossfade_audio.py','test_pipe_lifecycle.py','test_device_routing.py','test_windows_endpoint_ids.py','test_e2e_synthetic.py')) { Invoke-Checked $venv @('-m','unittest','discover','-s','tests','-p',$pattern,'-v') }
    Push-Location electron-ui
    try { Invoke-Checked (Need 'npm.cmd') @('test') } finally { Pop-Location }
 }
 'FFmpegSource' { Invoke-Checked 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File','developer/SourceDependencies.ps1','-Tool','FFmpeg') }
 'ElectronSource' { Invoke-Checked 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File','developer/SourceDependencies.ps1','-Tool','Electron') }
 'Backup' {
    $git = Need 'git.exe'
    $prefix = (& $git rev-parse --show-prefix)
    if ($LASTEXITCODE -ne 0) { throw 'Backup benoetigt einen Git-Checkout.' }
    $dirty = & $git status --porcelain -- .
    if ($LASTEXITCODE -ne 0 -or $dirty) { throw 'Ungesicherte Aenderungen: zuerst separat sichern. Git-Archiv enthaelt nur Commit-Dateien.' }
    $dest = Join-Path $root ('developer/backups/source-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '.zip')
    New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
    $tree = if ($prefix) { 'HEAD:' + $prefix.TrimEnd('/') } else { 'HEAD' }
    Invoke-Checked $git @('archive','--format=zip',("--output=$dest"),$tree)
    Get-FileHash $dest -Algorithm SHA256
 }
}
Write-Host "Aktion $Action abgeschlossen."
