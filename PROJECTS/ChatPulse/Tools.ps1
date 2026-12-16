param([ValidateSet('Menu','Check','Install','Update','Start','Test','Portable','Installer','All','Source')][string]$Action='Menu')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$env:ELECTRON_CACHE=Join-Path $PSScriptRoot '.tools/electron-cache'
$env:ELECTRON_BUILDER_CACHE=Join-Path $PSScriptRoot '.tools/builder-cache'
function Run-Checked($exe,$arguments){& $exe @arguments;if($LASTEXITCODE -ne 0){throw "Command failed ($LASTEXITCODE): $exe $arguments"}}
function Setup($flags){Run-Checked 'powershell.exe' (@('-NoProfile','-ExecutionPolicy','Bypass','-File',(Join-Path $PSScriptRoot 'Bootstrap.ps1'))+$flags)}
function Perform($Choice){
 if($Choice -eq 'Check'){Setup @('-CheckOnly');return}
 if($Choice -eq 'Install'){Setup @();return}
 if($Choice -eq 'Update'){Setup @('-Update');return}
 if($Choice -eq 'Start'){Setup @('-Start');return}
 # Paket-Builds dürfen keine fremden PATH-Shims oder dynamisch verlinkten
 # FFmpeg-Binaries kopieren. Der lokale, hashgeprüfte Build wird verwendet.
 if($Choice -in @('Portable','Installer','All')){Setup @('-BundleTools')}else{Setup @()}
 $cfg=Get-Content '.tools/runtime.json' -Raw|ConvertFrom-Json
 if($Choice -eq 'Test'){
  Run-Checked $cfg.node @('scripts/test.cjs')
  Run-Checked $cfg.node @('tests/smoke.cjs')
  Run-Checked $cfg.python @('tests/verify_pipeline.py')
  return
 }
 if($Choice -eq 'Source'){Run-Checked $cfg.node @('scripts/source-zip.cjs');return}
 Run-Checked $cfg.node @('scripts/stage-runtime.cjs')
 $targets=@('portable')
 if($Choice -eq 'Installer'){$targets=@('nsis')}
 if($Choice -eq 'All'){$targets=@('portable','nsis')}
 Run-Checked $cfg.node (@('node_modules/electron-builder/out/cli/cli.js','--config','electron-builder.config.cjs','--win')+$targets+@('--x64'))
 Write-Host 'Build complete. Outputs in dist/. Portable and installer include Python, yt-dlp, FFmpeg, FFprobe, Node and Electron.' -ForegroundColor Green
}
if($Action -ne 'Menu'){try{Perform $Action;exit 0}catch{Write-Host $_ -ForegroundColor Red;exit 1}}
while($true){
 Write-Host ''
 Write-Host '========== CHATPULSE / WINDOWS BUILD CENTER ==========' -ForegroundColor Magenta
 Write-Host ' 1  Check system/build dependencies and versions (read only)'
 Write-Host ' 2  Install missing dependencies (project-local)'
 Write-Host ' 3  Check and explicitly update local dependencies'
 Write-Host ' 4  Test / development start (one app window)'
 Write-Host ' 5  Run Python, Electron and offline audio tests'
 Write-Host ' 6  Build PORTABLE EXE with ALL runtime tools'
 Write-Host ' 7  Build Windows INSTALLER (NSIS, per-user)'
 Write-Host ' 8  Build SMALL SOURCE BACKUP ZIP (no dependencies)'
 Write-Host ' 0  Exit'
 $choice=Read-Host 'Select'
 if($choice -eq '0'){exit 0}
 $map=@{'1'='Check';'2'='Install';'3'='Update';'4'='Start';'5'='Test';'6'='Portable';'7'='Installer';'8'='Source'}
 if(-not $map.ContainsKey($choice)){Write-Host 'Invalid choice';continue}
 try{Perform $map[$choice]}catch{Write-Host $_ -ForegroundColor Red}
 Read-Host 'Press Enter to return to menu'|Out-Null
}
