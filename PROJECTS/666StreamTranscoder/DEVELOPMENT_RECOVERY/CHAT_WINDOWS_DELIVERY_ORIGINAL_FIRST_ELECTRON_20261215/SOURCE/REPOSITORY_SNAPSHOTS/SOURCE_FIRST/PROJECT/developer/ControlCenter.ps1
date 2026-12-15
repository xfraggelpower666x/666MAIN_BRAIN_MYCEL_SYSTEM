# Eigenstaendiges Entwicklungsfenster; keine Anwendungsabhaengigkeiten.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent $PSScriptRoot
$logDir = Join-Path $root 'developer/logs'
New-Item -ItemType Directory -Force $logDir | Out-Null
$form = New-Object Windows.Forms.Form
$form.Text = '666StreamTranscoder - SOURCE FIRST BUILD CONTROL'
$form.Size = New-Object Drawing.Size(900,760)
$form.MinimumSize = New-Object Drawing.Size(760,650)
$form.BackColor = [Drawing.Color]::FromArgb(12,16,26)
$form.ForeColor = [Drawing.Color]::White
$form.StartPosition = 'CenterScreen'
$layout = New-Object Windows.Forms.TableLayoutPanel
$layout.Dock = 'Fill'
$layout.Padding = New-Object Windows.Forms.Padding(16)
$layout.ColumnCount = 1
$layout.RowCount = 4
foreach ($height in @(55,310,30)) { $layout.RowStyles.Add((New-Object Windows.Forms.RowStyle([Windows.Forms.SizeType]::Absolute,$height))) | Out-Null }
$layout.RowStyles.Add((New-Object Windows.Forms.RowStyle([Windows.Forms.SizeType]::Percent,100))) | Out-Null
$form.Controls.Add($layout)
$title = New-Object Windows.Forms.Label
$title.Text = '666SOUNDsDESIGn | VISUAL BUILD CONTROL'
$title.ForeColor = [Drawing.Color]::Cyan
$title.Font = New-Object Drawing.Font('Segoe UI',18,[Drawing.FontStyle]::Bold)
$title.Dock = 'Fill'
$layout.Controls.Add($title,0,0)
$panel = New-Object Windows.Forms.FlowLayoutPanel
$panel.Dock = 'Fill'
$panel.AutoScroll = $true
$layout.Controls.Add($panel,0,1)
$status = New-Object Windows.Forms.Label
$status.Text = 'Bereit - System zuerst pruefen.'
$status.Dock = 'Fill'
$status.ForeColor = [Drawing.Color]::Cyan
$layout.Controls.Add($status,0,2)
$console = New-Object Windows.Forms.TextBox
$console.Multiline = $true
$console.ReadOnly = $true
$console.ScrollBars = 'Both'
$console.WordWrap = $false
$console.Dock = 'Fill'
$console.BackColor = [Drawing.Color]::FromArgb(5,9,15)
$console.ForeColor = [Drawing.Color]::White
$console.Font = New-Object Drawing.Font('Consolas',10)
$layout.Controls.Add($console,0,3)
$script:proc = $null
$script:log = $null
$script:err = $null
$buttons = New-Object Collections.ArrayList
function Start-Task([string]$action) {
  if ($script:proc -and -not $script:proc.HasExited) { return }
  if ($action -in @('InstallTools','Prepare','BuildPortable','BuildSetup','BuildAll','FFmpegSource','ElectronSource')) {
    if ([Windows.Forms.MessageBox]::Show('Lokale Einrichtung/Build kann freie Abhaengigkeiten herunterladen und Zeit/Speicher benoetigen. Fortfahren?','Build Control','YesNo','Question') -ne 'Yes') { return }
  }
  $extra = @()
  if ($action -in @('Delta','Rollback')) {
    $dialog = New-Object Windows.Forms.OpenFileDialog
    $dialog.Filter = 'JSON manifest (*.json)|*.json'
    if ($dialog.ShowDialog() -ne 'OK') { $dialog.Dispose(); return }
    $extra = @('-InputPath',('"' + $dialog.FileName + '"'))
    $dialog.Dispose()
    if ([Windows.Forms.MessageBox]::Show('Lokale Quelldateien anhand des Manifests ersetzen?','Build Control','YesNo','Warning') -ne 'Yes') { return }
  }
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
  $script:log = Join-Path $logDir "$stamp-$action.log"
  $script:err = Join-Path $logDir "$stamp-$action.stderr.log"
  $script:proc = Start-Process powershell.exe -ArgumentList (@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"' + (Join-Path $PSScriptRoot 'Tasks.ps1') + '"'),'-Action',$action) + $extra) -WorkingDirectory $root -RedirectStandardOutput $script:log -RedirectStandardError $script:err -WindowStyle Hidden -PassThru
  foreach ($b in $buttons) { $b.Enabled = $false }
  $status.Text = "$action laeuft..."
}
$actions = [ordered]@{'System pruefen'='Check';'Abhaengigkeiten einrichten'='Prepare';'Python starten'='RunPython';'Electron starten'='RunElectron';'Portable EXE bauen'='BuildPortable';'Setup bauen'='BuildSetup';'EXE + Setup bauen'='BuildAll';'Regression testen'='Test';'FFmpeg Source-Build'='FFmpegSource';'Electron Source-Build'='ElectronSource';'Quellcode-Backup'='Backup';'Grundwerkzeuge installieren'='InstallTools';'Delta einspielen'='Delta';'Rollback ausfuehren'='Rollback'}
foreach ($entry in $actions.GetEnumerator()) {
  $b = New-Object Windows.Forms.Button
  $b.Text = $entry.Key
  $b.Tag = $entry.Value
  $b.Size = New-Object Drawing.Size(245,44)
  $b.BackColor = [Drawing.Color]::FromArgb(42,27,64)
  $b.ForeColor = [Drawing.Color]::White
  $b.FlatStyle = 'Flat'
  $b.Add_Click({ param($sender,$eventArgs) try { Start-Task $sender.Tag } catch { $status.Text = $_.Exception.Message } })
  $panel.Controls.Add($b)
  [void]$buttons.Add($b)
}
foreach ($entry in @(@('Logs oeffnen',$logDir),@('Build-Ausgaben',$root))) {
  $b = New-Object Windows.Forms.Button
  $b.Text = $entry[0]; $b.Tag = $entry[1]
  $b.Size = New-Object Drawing.Size(245,44)
  $b.Add_Click({ param($sender,$eventArgs) Start-Process explorer.exe -ArgumentList ('"' + $sender.Tag + '"') })
  $panel.Controls.Add($b)
}
$timer = New-Object Windows.Forms.Timer
$timer.Interval = 1000
$timer.Add_Tick({
  if (-not $script:proc) { return }
  $body = Get-Content -LiteralPath $script:log -Tail 160 -ErrorAction SilentlyContinue
  $errors = Get-Content -LiteralPath $script:err -Tail 80 -ErrorAction SilentlyContinue
  $console.Text = (($body + $errors) -join [Environment]::NewLine)
  $console.SelectionStart = $console.TextLength
  $console.ScrollToCaret()
  if ($script:proc.HasExited) {
    $status.Text = "Beendet: Exit $($script:proc.ExitCode) | $([IO.Path]::GetFileName($script:log))"
    foreach ($b in $buttons) { $b.Enabled = $true }
    $script:proc.Dispose()
    $script:proc = $null
  }
})
$form.Add_FormClosing({ param($sender,$e) if ($script:proc -and -not $script:proc.HasExited) { $e.Cancel = $true; [Windows.Forms.MessageBox]::Show('Ein Vorgang laeuft noch. Erst abschliessen.') | Out-Null } })
$timer.Start()
[void]$form.ShowDialog()
$timer.Dispose()
