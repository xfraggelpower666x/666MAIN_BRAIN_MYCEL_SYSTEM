param([switch]$CheckOnly,[switch]$Update,[switch]$Start,[switch]$Build,[switch]$BundleTools)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
# PowerShell 5.1 can inherit a PowerShell 7 module path from CI.
$env:PSModulePath=(Join-Path $PSHOME 'Modules')+';'+$env:PSModulePath
Set-Location $PSScriptRoot
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
$Tools=Join-Path $PSScriptRoot '.tools'
function Say($s){Write-Host $s -ForegroundColor Cyan}
function Run($exe,$arguments){ & $exe @arguments; if($LASTEXITCODE -ne 0){throw "Command failed ($LASTEXITCODE): $exe $arguments"} }
function Print-Version($exe,$argument){if(-not $exe){return};try{$p=New-Object System.Diagnostics.Process;$p.StartInfo.FileName=$exe;$p.StartInfo.Arguments=$argument;$p.StartInfo.UseShellExecute=$false;$p.StartInfo.CreateNoWindow=$true;$p.StartInfo.RedirectStandardOutput=$true;$p.StartInfo.RedirectStandardError=$true;[void]$p.Start();$o=$p.StandardOutput.ReadToEnd();$e=$p.StandardError.ReadToEnd();$p.WaitForExit();Write-Host (($o -split "`r?`n")[0])}catch{Write-Warning "Version probe failed: $exe"}}
function Get-File($url,$dest){Say "Download: $url";Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $dest}
function Get-Sha256($file){
 $stream=[System.IO.File]::OpenRead((Resolve-Path -LiteralPath $file).Path)
 $algorithm=[System.Security.Cryptography.SHA256]::Create()
 try{return [BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-','').ToLowerInvariant()}
 finally{$algorithm.Dispose();$stream.Dispose()}
}
function Find-Python {
 $candidates=@()
 if(Test-Path "$Tools/python/python.exe"){$candidates+="$Tools/python/python.exe"}
 foreach($name in @('python.exe','python3.exe','py.exe')){ $c=Get-Command $name -ErrorAction SilentlyContinue;if($c){$candidates+=$c.Source} }
 foreach($c in $candidates){try{$r=& $c -c 'import sys; sys.exit(1) if not (3,11)<=sys.version_info[:2]<(3,15) else print(sys.executable)' 2>$null;if($LASTEXITCODE -eq 0 -and $r -and (Test-Path $r)){return [string]$r}}catch{}}
 return $null
}
$Python=Find-Python
$Node=$null
if(Test-Path "$Tools/node/node.exe"){$Node="$Tools/node/node.exe"}else{$c=Get-Command node.exe -ErrorAction SilentlyContinue;if($c){$Node=$c.Source}}
if($Node){$v=& $Node -p 'process.versions.node.match(/\d+/)[0]';if([int]$v -lt 22 -or -not (Test-Path (Join-Path (Split-Path $Node) 'npm.cmd'))){$Node=$null}}
$Ffmpeg=$null;$Ffprobe=$null
foreach($name in @('ffmpeg','ffprobe')){$found=$null;if(Test-Path "$Tools/ffmpeg/bin/$name.exe"){$found="$Tools/ffmpeg/bin/$name.exe"}else{$c=Get-Command "$name.exe" -ErrorAction SilentlyContinue;if($c){$found=$c.Source}};if($name -eq 'ffmpeg'){$Ffmpeg=$found}else{$Ffprobe=$found}}
Say "CHATPULSE dependency report (no admin, no global changes)"
Write-Host "Python base (3.11-3.14): $Python"
Write-Host "Node (>=22): $Node"
Write-Host "FFmpeg: $Ffmpeg"
Write-Host "FFprobe: $Ffprobe"
Write-Host "PowerShell: $($PSVersionTable.PSVersion)"
Print-Version $Python '--version'
Print-Version $Node '--version'
Print-Version $Ffmpeg '-version'
Print-Version $Ffprobe '-version'
if($Node){$npmPackage=Join-Path (Split-Path $Node) 'node_modules/npm/package.json';if(Test-Path $npmPackage){Write-Host ('npm: '+(Get-Content $npmPackage -Raw|ConvertFrom-Json).version)}}
if(Test-Path 'node_modules/electron-builder/package.json'){Write-Host ('electron-builder: '+(Get-Content 'node_modules/electron-builder/package.json' -Raw|ConvertFrom-Json).version)}else{Write-Host 'electron-builder: MISSING (installed by npm setup)'}
$Venv=Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if(Test-Path $Venv){& $Venv --version; & $Venv 'scripts/probe.py'}else{Write-Host 'Python venv: MISSING'}
if(Test-Path 'node_modules/electron/dist/electron.exe'){Write-Host ('Electron: '+(Get-Content 'node_modules/electron/package.json' -Raw|ConvertFrom-Json).version)}else{Write-Host 'Electron: MISSING'}
try{
 $latest=Invoke-RestMethod -Uri 'https://pypi.org/pypi/yt-dlp/json' -TimeoutSec 12
 Write-Host "Available yt-dlp: $($latest.info.version) (project package version pinned in requirements.txt)"
 $releases=Invoke-RestMethod -Uri 'https://nodejs.org/dist/index.json' -TimeoutSec 12
 $lts=$releases|Where-Object {$_.lts -ne $false}|Select-Object -First 1
 Write-Host "Available Node LTS: $($lts.version)"
 $er=Invoke-RestMethod -Uri 'https://registry.npmjs.org/electron/latest' -TimeoutSec 12
 Write-Host "Available Electron: $($er.version)"
 Write-Host 'FFmpeg releases: https://www.gyan.dev/ffmpeg/builds/ (reused PATH builds are never modified)'
}catch{Write-Warning "Update availability unavailable: $_"}
if($CheckOnly){Say 'CheckOnly completed; no dependencies modified.';exit 0}
New-Item -ItemType Directory -Force $Tools | Out-Null
if(-not $Python){
 # Portable CPython, project-local; no installer, registry or PATH changes.
 $release=Invoke-RestMethod -Headers @{'User-Agent'='ChatPulse-Setup'} -Uri 'https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest'
 $asset=$release.assets|Where-Object {$_.name -match '^cpython-3\.13\..*x86_64-pc-windows-msvc-install_only\.tar\.gz$'}|Select-Object -First 1
 if(-not $asset -or $asset.digest -notmatch '^sha256:[a-f0-9]{64}$'){throw 'Verified portable Python asset unavailable'}
 $archive=Join-Path $Tools 'python.tar.gz';Get-File $asset.browser_download_url $archive
 if((Get-Sha256 $archive) -ne $asset.digest.Substring(7)){throw 'Python SHA256 verification failed'}
 Run 'tar.exe' @('-xzf',$archive,'-C',$Tools)
 Remove-Item $archive
 $Python=Join-Path $Tools 'python/python.exe'
 if(-not (Test-Path $Python)){throw 'Portable Python executable missing after extraction'}
}
if(-not $Node -or ($Update -and $Node.StartsWith($Tools))){
 $releases=Invoke-RestMethod 'https://nodejs.org/dist/index.json';$release=$releases|Where-Object {$_.lts -ne $false}|Select-Object -First 1
 $name="node-$($release.version)-win-x64.zip";$url="https://nodejs.org/dist/$($release.version)";$zip=Join-Path $Tools $name
 Get-File "$url/$name" $zip
 $sums=(Invoke-WebRequest -UseBasicParsing "$url/SHASUMS256.txt").Content
 $hash=Get-Sha256 $zip
 if($sums -notmatch "(?m)^$hash\s+$([regex]::Escape($name))\s*$"){throw 'Node SHA256 verification failed'}
 $unpack=Join-Path $Tools 'node-unpack';Expand-Archive -Force $zip $unpack
 if(Test-Path "$Tools/node"){Remove-Item -Recurse -Force "$Tools/node"};Move-Item "$unpack/node-$($release.version)-win-x64" "$Tools/node";Remove-Item -Recurse -Force $unpack;Remove-Item $zip
 $Node="$Tools/node/node.exe"
}
$env:PATH="$(Split-Path $Node);$env:PATH"
if(Test-Path $Venv){
 & $Venv -c 'import sys; sys.exit(0 if (3,11)<=sys.version_info[:2]<(3,15) else 1)'
 if($LASTEXITCODE -ne 0){
  # Alte projektlokale Laufzeit erhalten, statt sie still zu löschen.
  $oldVenv=Join-Path $Tools ('venv-backup-'+[guid]::NewGuid().ToString('N'))
  Move-Item -LiteralPath (Join-Path $PSScriptRoot '.venv') -Destination $oldVenv
  Say "Previous incompatible venv preserved: $oldVenv"
 }
}
if(-not (Test-Path $Venv)){Run $Python @('-m','venv',(Join-Path $PSScriptRoot '.venv'))}
Run $Venv @('-m','pip','--version')
Run $Venv @('-m','pip','install','-r','requirements.txt')
Run $Venv @('-m','pip','check')
if(-not $Ffmpeg -or -not $Ffprobe -or ($Update -and $Ffmpeg.StartsWith($Tools)) -or ($BundleTools -and (-not (Test-Path "$Tools/ffmpeg/bin/ffmpeg.exe") -or -not (Test-Path "$Tools/ffmpeg/bin/ffprobe.exe")))){
 $zip=Join-Path $Tools 'ffmpeg.zip';$url='https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'
 Get-File $url $zip
 $sum=(Invoke-WebRequest -UseBasicParsing ($url+'.sha256')).Content.Trim().Split(' ')[0].ToLower()
 if((Get-Sha256 $zip) -ne $sum){throw 'FFmpeg SHA256 verification failed'}
 $unpack=Join-Path $Tools 'ffmpeg-unpack';Expand-Archive -Force $zip $unpack
 $folder=Get-ChildItem $unpack -Directory|Select-Object -First 1
 if(Test-Path "$Tools/ffmpeg"){Remove-Item -Recurse -Force "$Tools/ffmpeg"};Move-Item $folder.FullName "$Tools/ffmpeg";Remove-Item -Recurse -Force $unpack;Remove-Item $zip
 $Ffmpeg="$Tools/ffmpeg/bin/ffmpeg.exe";$Ffprobe="$Tools/ffmpeg/bin/ffprobe.exe"
}
$npm=Join-Path (Split-Path $Node) 'npm.cmd'
$lockHash=Get-Sha256 'package-lock.json'
$lockStamp=Join-Path $Tools 'npm-lock.sha256'
$installedHash=if(Test-Path $lockStamp){(Get-Content $lockStamp -Raw).Trim()}else{''}
if($Update -or $lockHash -ne $installedHash -or -not (Test-Path 'node_modules/electron/package.json') -or -not (Test-Path 'node_modules/electron-builder/package.json') -or -not (Test-Path 'node_modules/playwright/package.json') -or -not (Test-Path 'node_modules/yazl/package.json')){
 Run $npm @('ci','--no-audit','--no-fund')
 Set-Content -Encoding ASCII $lockStamp $lockHash
}
if(-not (Test-Path 'node_modules/electron/dist/electron.exe')){Run $Node @('node_modules/electron/install.js')}
@{python=$Venv;node=$Node;ffmpeg=$Ffmpeg;ffprobe=$Ffprobe}|ConvertTo-Json|Set-Content -Encoding UTF8 "$Tools/runtime.json"
Run $Venv @('-m','unittest','discover','-s','tests','-p','test_*.py')
Run $Venv @('-m','yt_dlp','--version')
Run $Ffmpeg @('-version')
Say 'READY. Start.bat launches the application. Existing system tools were not changed.'
if($Build){Run $Node @('scripts/source-zip.cjs')}
if($Start){Run $npm @('start')}
