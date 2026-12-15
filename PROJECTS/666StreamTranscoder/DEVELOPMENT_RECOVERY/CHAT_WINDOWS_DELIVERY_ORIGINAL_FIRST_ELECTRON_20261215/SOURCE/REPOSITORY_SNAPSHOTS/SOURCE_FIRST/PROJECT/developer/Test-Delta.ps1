$ErrorActionPreference='Stop'
$root=Join-Path ([IO.Path]::GetTempPath()) ('666delta-'+[guid]::NewGuid())
$delta=Join-Path $PSScriptRoot 'Delta.ps1'
try {
  New-Item -ItemType Directory -Force "$root/developer","$root/radiostreamer","$root/in/payload/radiostreamer" | Out-Null
  $target="$root/radiostreamer/probe.py"; $payload="$root/in/payload/radiostreamer/probe.py"; $manifest="$root/in/delta.json"
  Set-Content -LiteralPath $target 'before'; Set-Content -LiteralPath $payload 'after'
  $before=(Get-FileHash $target).Hash; $after=(Get-FileHash $payload).Hash
  function Save-Manifest($a,$b,$path='radiostreamer/probe.py') { @{schema=1;files=@(@{path=$path;before=$a;after=$b})} | ConvertTo-Json -Depth 5 | Set-Content $manifest }
  Save-Manifest $before $before
  $rejected=$false
  try { & $delta -Action Apply -InputPath $manifest -Root $root } catch { $rejected=$true }
  if (-not $rejected -or (Get-FileHash $target).Hash -ne $before) { throw 'Conflict guard failed' }
  Save-Manifest $before $after '../probe.py'
  $rejected=$false
  try { & $delta -Action Apply -InputPath $manifest -Root $root } catch { $rejected=$true }
  if (-not $rejected) { throw 'Traversal guard failed' }
  Save-Manifest $before $after
  & $delta -Action Apply -InputPath $manifest -Root $root
  if ((Get-FileHash $target).Hash -ne $after) { throw 'Apply failed' }
  $rollback=Get-ChildItem "$root/developer/backups" -Filter rollback.json -Recurse | Select-Object -First 1
  & $delta -Action Rollback -InputPath $rollback.FullName -Root $root
  if ((Get-FileHash $target).Hash -ne $before) { throw 'Rollback failed' }
  Write-Host 'DELTA CONTRACT PASS: conflict, traversal, apply, rollback'
} finally { Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue }
