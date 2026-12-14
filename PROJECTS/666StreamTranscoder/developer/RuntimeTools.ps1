# Lokale Runtime-Binaries, keine Compileranweisungen im Anwenderprogramm.
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force bin,build/cache | Out-Null
if (-not (Test-Path bin/ffmpeg.exe)) {
  $asset='ffmpeg-n8.1-latest-win64-lgpl-8.1.zip'
  $zip=Join-Path $root "build/cache/$asset"
  if (-not (Test-Path $zip)) {
    Invoke-WebRequest -UseBasicParsing "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/$asset" -OutFile "$zip.part"
    Move-Item "$zip.part" $zip
  }
  $stage=Join-Path $root ('build/cache/ffmpeg-'+[guid]::NewGuid())
  Expand-Archive -LiteralPath $zip -DestinationPath $stage
  $exe=Get-ChildItem $stage -Filter ffmpeg.exe -Recurse -File | Select-Object -First 1
  if (-not $exe) { throw 'FFmpeg fehlt im Archiv.' }
  $license=Join-Path $exe.Directory.Parent.FullName 'LICENSE.txt'
  if (-not (Test-Path $license)) { throw 'FFmpeg Lizenz fehlt.' }
  Copy-Item $license bin/FFMPEG-LICENSE.txt
  Copy-Item $exe.FullName bin/ffmpeg.exe
}
$enc=& bin/ffmpeg.exe -hide_banner -encoders
if ($LASTEXITCODE -ne 0 -or -not ($enc -match 'libmp3lame')) { throw 'FFmpeg MP3-Pruefung fehlgeschlagen.' }
if (-not (Test-Path bin/yt-dlp.exe)) {
  Invoke-WebRequest -UseBasicParsing 'https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe' -OutFile bin/yt-dlp.exe.part
  Move-Item bin/yt-dlp.exe.part bin/yt-dlp.exe
}
& bin/yt-dlp.exe --version
if ($LASTEXITCODE -ne 0) { throw 'yt-dlp check failed' }
