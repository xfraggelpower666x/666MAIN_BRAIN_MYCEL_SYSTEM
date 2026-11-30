# R14 Windows host acceptance: safe read-only inventory. Never starts broadcast.
param([string]$EngineExe="",[string]$ElectronExe="")
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $PSScriptRoot
if (-not $EngineExe) { $EngineExe=Join-Path $root "dist/3DX Radio Streamer/3DX Radio Streamer.exe" }
if (-not $ElectronExe) {
  $candidate=Get-ChildItem (Join-Path $root "electron-ui/dist-r14") -Filter "*PORTABLE*.exe" -File -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($candidate) { $ElectronExe=$candidate.FullName }
}
$paths=@($EngineExe,$ElectronExe)
$results=@()
foreach ($item in $paths) {
  $exists=(![string]::IsNullOrWhiteSpace($item)) -and (Test-Path $item -PathType Leaf)
  $sha=if($exists){(Get-FileHash $item -Algorithm SHA256).Hash}else{""}
  $results+= [pscustomobject]@{Path=$item;Exists=$exists;SHA256=$sha}
}
$results|Format-Table -AutoSize
if ($results.Exists -contains $false) { throw "Windows artifacts not found; build not accepted." }
$state=Join-Path $env:APPDATA "3DXRadioStreamer/desktop-status-v1.json"
if (Test-Path $state) {
  $data=Get-Content $state -Raw | ConvertFrom-Json
  Write-Host "Status file observed (local): schema=$($data.schema) state=$($data.status)"
  Write-Host "Fresh live state requires both Windows programs running and <=5s telemetry."
} else { Write-Host "No status file (offline); start the original 3DX GUI manually." }
Write-Host "Hardware acceptance OPEN: manually verify WASAPI, VB-CABLE loop guard, real encoder, reconnect, monitor, GO LIVE, OFF AIR and SKIP on actual Windows PC."
