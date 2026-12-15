# Ausschliesslich bestehende freigegebene Quelldateien ersetzen.
param([ValidateSet('Apply','Rollback')][string]$Action,[Parameter(Mandatory=$true)][string]$InputPath,[string]$Root=(Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference='Stop'
$Root=[IO.Path]::GetFullPath($Root)
function SafePath([string]$base,[string]$rel) {
  if ($rel -notmatch '^(radiostreamer|electron-ui|build|scripts|tests|developer)/[A-Za-z0-9_./-]+\.(py|ps1|cjs|js|html|css|json|md|txt|iss)$' -or $rel -match '(^|/)\.\.?(/|$)|(^|/)(node_modules|dist-r14|dist-preview|logs|backups|toolchains|cache|work|_keys\.py)(/|$)') { throw "Nicht erlaubter Pfad: $rel" }
  $base=[IO.Path]::GetFullPath($base)
  $full=[IO.Path]::GetFullPath((Join-Path $base $rel))
  if (-not $full.StartsWith($base.TrimEnd('\','/')+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Pfad ausserhalb Basis' }
  $cur=$full
  while ($cur -and $cur -ne $base) {
    if (Test-Path -LiteralPath $cur) { if ((Get-Item -Force -LiteralPath $cur).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point verboten' } }
    $cur=Split-Path -Parent $cur
  }
  return $full
}
function Hash([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$manifest=Get-Content -LiteralPath $InputPath -Raw | ConvertFrom-Json
if ($manifest.schema -ne 1 -or -not $manifest.files -or $manifest.files.Count -gt 100) { throw 'Manifest ungueltig' }
$payload=Join-Path (Split-Path -Parent ([IO.Path]::GetFullPath($InputPath))) 'payload'
$backup=Join-Path $Root ('developer/backups/delta-'+[guid]::NewGuid())
$lock=Join-Path $Root 'developer/delta.lock'
$handle=[IO.File]::Open($lock,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try {
  $seen=@{}; $plan=@()
  foreach ($f in $manifest.files) {
    if ($seen.ContainsKey($f.path)) { throw 'Doppelter Pfad' }; $seen[$f.path]=$true
    $target=SafePath $Root $f.path
    $source=SafePath $payload $f.path
    if ($f.before -notmatch '^[a-fA-F0-9]{64}$' -or $f.after -notmatch '^[a-fA-F0-9]{64}$') { throw 'SHA256 fehlt' }
    if ((Hash $target) -ne $f.before -or (Hash $source) -ne $f.after) { throw "SHA-Konflikt: $($f.path)" }
    $plan+= [pscustomobject]@{path=$f.path;target=$target;source=$source;before=$f.before;after=$f.after}
  }
  foreach ($f in $plan) {
    $save=Join-Path (Join-Path $backup 'payload') $f.path
    New-Item -ItemType Directory -Force (Split-Path -Parent $save) | Out-Null
    Copy-Item -LiteralPath $f.target -Destination $save
    if ((Hash $save) -ne $f.before) { throw 'Backup SHA falsch' }
  }
  @{schema=1;files=@($plan | ForEach-Object { @{path=$_.path;before=$_.after;after=$_.before} })} | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 (Join-Path $backup 'rollback.json')
  $done=@()
  try {
    foreach ($f in $plan) {
      if ((Hash $f.target) -ne $f.before) { throw 'Datei zwischenzeitlich geaendert' }
      $tmp=$f.target+'.'+[guid]::NewGuid()+'.tmp'
      Copy-Item -LiteralPath $f.source -Destination $tmp
      if ((Hash $tmp) -ne $f.after) { throw 'Staging SHA falsch' }
      [IO.File]::Replace($tmp,$f.target,($tmp+'.previous'))
      $done+= $f
      if ((Hash $f.target) -ne $f.after) { throw 'Readback SHA falsch' }
    }
  } catch {
    foreach ($f in $done) {
      $save=Join-Path (Join-Path $backup 'payload') $f.path
      $tmp=$f.target+'.'+[guid]::NewGuid()+'.restore'
      Copy-Item -LiteralPath $save -Destination $tmp
      [IO.File]::Replace($tmp,$f.target,($tmp+'.previous'))
      if ((Hash $f.target) -ne $f.before) { throw "Rollback fehlgeschlagen: $backup" }
    }
    throw
  }
  Write-Host "$Action erfolgreich. Rueckweg: $backup\rollback.json"
} finally { $handle.Dispose() }
