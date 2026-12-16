[CmdletBinding()]
param([Parameter(Mandatory = $true)][string]$ArchivePath)
$ErrorActionPreference = 'Stop'

# Guarded C09 source import. Uses existing Git Credential Manager only.
# Adds files only below source/C09; never replaces existing project files.

$RepoUrl = 'https://github.com/xfraggelpower666x/666MAIN_BRAIN_MYCEL_SYSTEM.git'
$Branch = '666MAIN_BRAIN'
$ExpectedMainlineAncestor = '44dd6f35898a6ab1087091900b05f7318f879161'
$BackupBranch = 'backup/mp3-manager-before-c09-mainbrain-20261216'
$ExpectedBackupHead = '76b4fb380a4518f8612683af0cfc0fc5af2bb5c7'
$TargetRelativePath = 'PROJECTS/L.Y.V.R.A._-_MP3_MANAGER/source/C09'
$ExpectedArchiveSha256 = '3bb48c044052cd1bcce16c6180f3594eb86b93472e51cf8697c298eb0da588ba'
$ExpectedZipEntries = 301
$ExpectedUncompressedBytes = 23891788
$ExpectedManifestFiles = 300

function Get-RemoteHead {
    param([string]$RefName)
    $output = & git ls-remote --heads $RepoUrl $RefName 2>&1
    if ($LASTEXITCODE -ne 0) { throw "GitHub-Read fehlgeschlagen: $($output -join ' ')" }
    $line = @($output | Where-Object { $_ -match '^[0-9a-f]{40}\s' } | Select-Object -First 1)
    if ($line.Count -eq 0) { return $null }
    return (($line[0] -split '\s+')[0]).Trim()
}
function Invoke-RepoGit {
    param([string[]]$GitArgs)
    $output = & git -C $RepoDirectory @GitArgs 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Git-Befehl fehlgeschlagen: git $($GitArgs -join ' ') $([Environment]::NewLine) $($output -join [Environment]::NewLine)"
    }
    return (($output | ForEach-Object { [string]$_ }) -join [Environment]::NewLine).Trim()
}

try {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git fehlt im PATH.' }
    $ArchivePath = (Resolve-Path -LiteralPath $ArchivePath).Path
    $archiveHash = (Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($archiveHash -ne $ExpectedArchiveSha256) { throw "C09-SHA256 stimmt nicht: $archiveHash" }

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [System.IO.Compression.ZipFile]::OpenRead($ArchivePath)
    try {
        $entryCount = $zip.Entries.Count
        [int64]$uncompressedBytes = 0
        foreach ($entry in $zip.Entries) {
            $uncompressedBytes += [int64]$entry.Length
            $name = $entry.FullName.Replace('\', '/')
            if ($name.StartsWith('/') -or $name -match '^[A-Za-z]:' -or $name -match '(^|/)\.\.(/|$)') {
                throw "Unsicherer ZIP-Pfad: $($entry.FullName)"
            }
        }
        if ($entryCount -ne $ExpectedZipEntries) { throw "ZIP-Eintragszahl $entryCount statt $ExpectedZipEntries." }
        if ($uncompressedBytes -ne $ExpectedUncompressedBytes) { throw "ZIP-Größe $uncompressedBytes statt $ExpectedUncompressedBytes." }
    } finally { $zip.Dispose() }

    $remoteMain = Get-RemoteHead "refs/heads/$Branch"
    $remoteBackup = Get-RemoteHead "refs/heads/$BackupBranch"
    if (-not $remoteMain) { throw 'MAIN_BRAIN-Branch nicht lesbar.' }
    if ($remoteBackup -ne $ExpectedBackupHead) { throw "Backup-Branch stimmt nicht: $remoteBackup. Keine Mutation." }

    $workRoot = Join-Path $env:TEMP ("LYVRA_MP3_MANAGER_C09_IMPORT_" + [guid]::NewGuid().ToString('N'))
    $RepoDirectory = Join-Path $workRoot 'repository'
    $ExtractDirectory = Join-Path $workRoot 'extracted'
    New-Item -ItemType Directory -Path $workRoot, $ExtractDirectory | Out-Null

    Write-Host '[1/7] MAIN BRAIN klonen (Git Credential Manager) ...' -ForegroundColor Cyan
    $cloneOutput = & git clone --branch $Branch --single-branch $RepoUrl $RepoDirectory 2>&1
    if ($LASTEXITCODE -ne 0) { throw "Clone fehlgeschlagen: $($cloneOutput -join ' ')" }
    $repoHead = (& git -C $RepoDirectory rev-parse HEAD 2>&1).Trim()
    if ($LASTEXITCODE -ne 0 -or $repoHead -ne $remoteMain) { throw "Clone-HEAD stimmt nicht mit zuvor gelesenem Remote-HEAD überein: $repoHead / $remoteMain" }
    & git -C $RepoDirectory merge-base --is-ancestor $ExpectedMainlineAncestor HEAD 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "MAIN_BRAIN liegt nicht auf der erwarteten Projektbasis $ExpectedMainlineAncestor. Keine Mutation." }
    $status = Invoke-RepoGit @('status', '--porcelain')
    if ($status) { throw 'Clone-Arbeitsbaum ist nicht sauber.' }

    $targetPath = Join-Path $RepoDirectory ($TargetRelativePath -replace '/', [IO.Path]::DirectorySeparatorChar)
    if (Test-Path -LiteralPath $targetPath) { throw "Ziel existiert bereits: $TargetRelativePath. Keine Überschreibung." }

    Write-Host '[2/7] ZIP entpacken ...' -ForegroundColor Cyan
    [System.IO.Compression.ZipFile]::ExtractToDirectory($ArchivePath, $ExtractDirectory)
    $manifestPath = Join-Path $ExtractDirectory 'C09_SHA256_MANIFEST.json'
    if (-not (Test-Path -LiteralPath $manifestPath)) { throw 'C09_SHA256_MANIFEST.json fehlt.' }
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if (-not $manifest.files) { throw 'Manifest-Dateiliste fehlt.' }
    $manifestProperties = @($manifest.files.PSObject.Properties)
    if ($manifestProperties.Count -ne $ExpectedManifestFiles) { throw "Manifest enthält $($manifestProperties.Count) statt 300 Dateien." }

    Write-Host '[3/7] 300 Quelldateien gegen SHA-256 prüfen ...' -ForegroundColor Cyan
    $verified = 0
    foreach ($property in $manifestProperties) {
        $relative = [string]$property.Name
        $safeRelative = $relative.Replace('/', [IO.Path]::DirectorySeparatorChar)
        $fullPath = [IO.Path]::GetFullPath((Join-Path $ExtractDirectory $safeRelative))
        $rootPrefix = [IO.Path]::GetFullPath($ExtractDirectory) + [IO.Path]::DirectorySeparatorChar
        if (-not $fullPath.StartsWith($rootPrefix, [StringComparison]::OrdinalIgnoreCase)) { throw "Unsicherer Manifest-Pfad: $relative" }
        if (-not (Test-Path -LiteralPath $fullPath -PathType Leaf)) { throw "Datei fehlt: $relative" }
        $actual = (Get-FileHash -LiteralPath $fullPath -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($actual -ne ([string]$property.Value).ToLowerInvariant()) { throw "SHA-256-Abweichung: $relative" }
        $verified++
    }

    Write-Host '[4/7] Originalstruktur additiv nach source/C09 kopieren ...' -ForegroundColor Cyan
    New-Item -ItemType Directory -Path $targetPath -Force | Out-Null
    Get-ChildItem -LiteralPath $ExtractDirectory -Force | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $targetPath -Recurse -Force
    }
    Invoke-RepoGit @('add', '--', $TargetRelativePath) | Out-Null
    $stagedOutput = Invoke-RepoGit @('diff', '--cached', '--name-only')
    $staged = @($stagedOutput -split '\r?\n' | Where-Object { $_ })
    if ($staged.Count -ne $ExpectedZipEntries) { throw "Staged-Dateien $($staged.Count) statt $ExpectedZipEntries." }
    foreach ($path in $staged) {
        if (-not $path.StartsWith("$TargetRelativePath/", [StringComparison]::Ordinal)) { throw "Unerwartete Stage-Datei: $path" }
    }

    Write-Host '[5/7] Lokalen Commit erstellen ...' -ForegroundColor Cyan
    Invoke-RepoGit @('commit', '-m', 'Import verified Electron C09 source into MAIN BRAIN project') | Out-Null
    $newCommit = (Invoke-RepoGit @('rev-parse', 'HEAD')).Trim()
    Write-Host "Manifest: $verified/$ExpectedManifestFiles; staged: $($staged.Count); commit: $newCommit" -ForegroundColor Green
    $approval = Read-Host 'MAIN-BRAIN-Branch 666MAIN_BRAIN jetzt aktualisieren? (JA/NEIN)'
    if ($approval -cne 'JA') {
        Write-Host 'ABBRUCH: Kein GitHub-Push. Lokaler Commit bleibt zur Recovery erhalten.' -ForegroundColor Yellow
        Write-Host "Recovery-Ordner: $workRoot"
        exit 2
    }

    Write-Host '[6/7] Fast-forward Push auf MAIN BRAIN ...' -ForegroundColor Cyan
    $pushOutput = & git -C $RepoDirectory push origin "HEAD:refs/heads/$Branch" 2>&1
    if ($LASTEXITCODE -ne 0) { throw "Push abgelehnt; kein Force-Push: $($pushOutput -join ' ')" }

    Write-Host '[7/7] Remote-Readback von 300 Quelldateien und Manifest ...' -ForegroundColor Cyan
    $fetchOutput = & git -C $RepoDirectory fetch origin "refs/heads/$Branch:refs/remotes/origin/$Branch" 2>&1
    if ($LASTEXITCODE -ne 0) { throw "Remote-Fetch fehlgeschlagen: $($fetchOutput -join ' ')" }
    $remoteHead = (Invoke-RepoGit @('rev-parse', "origin/$Branch")).Trim()
    if ($remoteHead -ne $newCommit) { throw "Remote-HEAD-Abweichung: $remoteHead" }

    $readbackCount = 0
    foreach ($property in $manifestProperties) {
        $relative = [string]$property.Name
        $localPath = Join-Path $targetPath ($relative.Replace('/', [IO.Path]::DirectorySeparatorChar))
        $localBlob = (Invoke-RepoGit @('hash-object', '--', $localPath)).Trim()
        $remoteRepoPath = "$TargetRelativePath/$relative"
        $remoteBlob = (Invoke-RepoGit @('rev-parse', ('origin/' + $Branch + ':' + $remoteRepoPath))).Trim()
        if ($localBlob -ne $remoteBlob) { throw "Provider-Blob-Readback-Abweichung: $relative" }
        $readbackCount++
    }
    $manifestLocal = Join-Path $targetPath 'C09_SHA256_MANIFEST.json'
    $manifestLocalBlob = (Invoke-RepoGit @('hash-object', '--', $manifestLocal)).Trim()
    $manifestRemoteBlob = (Invoke-RepoGit @('rev-parse', ('origin/' + $Branch + ':' + $TargetRelativePath + '/C09_SHA256_MANIFEST.json'))).Trim()
    if ($manifestLocalBlob -ne $manifestRemoteBlob) { throw 'Manifest-Provider-Readback fehlgeschlagen.' }

    Write-Host ''
    Write-Host 'REMOTE_READBACK_PASS' -ForegroundColor Green
    Write-Host "SOURCE_FILES_READBACK=$readbackCount/$ExpectedManifestFiles"
    Write-Host 'MANIFEST_READBACK=PASS'
    Write-Host "BRANCH_HEAD=$remoteHead"
    Write-Host "PROJECT_PATH=$TargetRelativePath"
    Write-Host 'PFS_WRITES=NONE; LYVRA_RUNTIME_WRITES=NONE'
    Write-Host "Recovery/Protokoll: $workRoot"
}
catch {
    Write-Host ''
    Write-Host '[FAIL / HOLD] C09-Import nicht abgeschlossen.' -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host 'Kein Force-Push ausgeführt. Vorhandene Originaldateien wurden nicht ersetzt.'
    exit 1
}
