# Optionale Source-Builds: getrennte, vom Entwickler vorbereitete Toolchains.
param([Parameter(Mandatory=$true)][ValidateSet('FFmpeg','Electron')][string]$Tool)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$work = Join-Path $root 'developer/toolchains'
New-Item -ItemType Directory -Force $work | Out-Null
if ($Tool -eq 'FFmpeg') {
  # MSYS2 MinGW64 shell muss installiert sein, inklusive gcc/make/nasm/lame.
  $bash = 'C:\msys64\msys2_shell.cmd'
  if (-not (Test-Path $bash)) { throw 'MSYS2 fehlt. Siehe developer/README-DE.md.' }
  $src = Join-Path $work 'ffmpeg'
  if (-not (Test-Path $src)) {
    & git.exe clone --depth 1 --branch n8.1 https://github.com/FFmpeg/FFmpeg.git $src
    if ($LASTEXITCODE -ne 0) { throw 'FFmpeg source checkout failed' }
  }
  $posix = $src.Replace('\','/')
  if ($posix -notmatch '^[A-Za-z]:/') { throw 'Lokaler Laufwerkspfad erforderlich.' }
  $posix = '/' + $posix.Substring(0,1).ToLowerInvariant() + $posix.Substring(2)
  if ($posix.Contains("'")) { throw 'Pfad mit Apostroph nicht unterstuetzt.' }
  & $bash -mingw64 -defterm -no-start -here -c "cd '$posix' && ./configure --disable-gpl --disable-nonfree --enable-libmp3lame && make -j2"
  if ($LASTEXITCODE -ne 0 -or -not (Test-Path (Join-Path $src 'ffmpeg.exe'))) { throw 'FFmpeg source build failed' }
  Write-Host "FFmpeg gebaut: $src\ffmpeg.exe. Vor Uebernahme Lizenz und Laufzeit-DLLs pruefen."
} else {
  # Electron upstream source build uses depot_tools/gclient and GN/Ninja.
  $src = Join-Path $work 'electron/src'
  if (-not (Test-Path (Join-Path $src 'electron/BUILD.gn'))) { throw 'Electron Chromium Checkout fehlt. Einmalig nach offizieller Upstream-Anleitung vorbereiten (README-DE.md).' }
  Push-Location $src
  try {
    & gn gen out/Release '--args=import("//electron/build/args/release.gn")'
    if ($LASTEXITCODE -ne 0) { throw 'GN failed' }
    & autoninja -C out/Release electron
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path 'out/Release/electron.exe')) { throw 'Electron source build failed' }
    Write-Host "Electron gebaut: $src/out/Release/electron.exe. Keine automatische Ersetzung des npm-Runtime-Pakets."
  } finally { Pop-Location }
}
