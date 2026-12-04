# Photo Gallery - copy the app to the watch

param(
    [string]$PrgPath = '',
    [switch]$Yes,
    [switch]$Detect
)

$ErrorActionPreference = 'Stop'
if ($Yes -or $Detect) {
    try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
}
$AppFileName = if ($PrgPath) { Split-Path -Leaf $PrgPath } else { 'PhotoGallery.prg' }
$AppBaseName = [System.IO.Path]::GetFileNameWithoutExtension($AppFileName)

function Write-Info([string]$Text)  { Write-Host "  $Text" }
function Write-Ok([string]$Text)    { Write-Host "  $Text" -ForegroundColor Green }
function Write-Warn([string]$Text)  { Write-Host "  WARNING: $Text" -ForegroundColor Yellow }
function Write-Err([string]$Text)   { Write-Host "  ERROR: $Text" -ForegroundColor Red }

function Show-ManualSteps {
    Write-Host ''
    Write-Host '  How to install the app manually:' -ForegroundColor Cyan
    Write-Host '   1. Connect the watch to the PC with the USB cable.'
    Write-Host '   2. Open File Explorer and click "This PC" on the left.'
    Write-Host '   3. Double-click the watch ("fenix 7X"), then "Primary" or "Internal Storage".'
    Write-Host '   4. Open the folder GARMIN and inside it the folder Apps.'
    Write-Host "   5. Copy this file into it:"
    Write-Host "        $PrgPath"
    Write-Host '   6. Wait until Windows has finished copying, then unplug the cable.'
    Write-Host '   7. On the watch: press START and choose "Photo Gallery".'
    Write-Host ''
}

function Ask-YesNo([string]$Question) {
    if ($Yes) { Write-Host "  $Question -> yes (automatic)"; return $true }
    while ($true) {
        $a = Read-Host "  $Question (Y/N)"
        if ($a -match '^\s*[jJyYsSoO]') { return $true }
        if ($a -match '^\s*[nN]')   { return $false }
    }
}

$Model = 'fenix7x'
try {
    $ini = Join-Path (Split-Path -Parent $PSScriptRoot) 'einstellungen.ini'
    foreach ($line in (Get-Content -LiteralPath $ini -Encoding UTF8)) {
        if ($line -match '^\s*geraet\s*=\s*([A-Za-z0-9 ]+)') { $Model = ($Matches[1] -replace '\s', '').ToLower() }
    }
} catch { }
$ModelName = if ($Model -eq 'fenix7') { 'Fenix 7' } else { 'Fenix 7X' }

function Test-IsModel([string]$Name) {
    if ($Model -eq 'fenix7') {
        return ($Name -match 'f.nix\s*7(\s|$)') -and ($Name -notmatch 'f.nix\s*7\s*(s|x|pro)\b')
    }
    return ($Name -match 'f.nix\s*7\s*x\b') -and ($Name -notmatch 'pro')
}

if (-not $Detect) {
    if ((-not $PrgPath) -or (-not (Test-Path -LiteralPath $PrgPath -PathType Leaf))) {
        Write-Err "The app file was not found: $PrgPath"
        Write-Info 'Please run BUILD_APP.bat first.'
        exit 1
    }
    $localSize = (Get-Item -LiteralPath $PrgPath).Length
    if ($localSize -le 0) {
        Write-Err 'The app file is empty. Please run BUILD_APP.bat again.'
        exit 1
    }
    Write-Info ("App file: {0} ({1:N0} KB)" -f $PrgPath, ($localSize / 1KB))
    Write-Info 'Looking for the watch ...'
}

$driveTargets = @()
foreach ($d in [System.IO.DriveInfo]::GetDrives()) {
    try {
        if (-not $d.IsReady) { continue }
        $apps = Join-Path $d.RootDirectory.FullName 'GARMIN\Apps'
        if (Test-Path -LiteralPath $apps -PathType Container) {
            $label = $d.VolumeLabel
            $driveTargets += [pscustomobject]@{ Apps = $apps; Name = "$($d.Name) $label" }
        }
    } catch { }
}

function Find-ChildFolder($Folder, [string]$Name) {
    try {
        foreach ($it in $Folder.Items()) {
            if ($it.IsFolder -and ($it.Name -ieq $Name)) { return $it.GetFolder }
        }
    } catch { }
    return $null
}

$mtpTargets = @()
try {
    $shell = New-Object -ComObject Shell.Application
    $thisPc = $shell.NameSpace(17)   # 17 = "Dieser PC"
    foreach ($dev in $thisPc.Items()) {
        try {
            if ($dev.IsFileSystem) { continue }       # normale Laufwerke: siehe Variante 1
            $devFolder = $dev.GetFolder
            if ($null -eq $devFolder) { continue }
            foreach ($storage in $devFolder.Items()) {
                if (-not $storage.IsFolder) { continue }
                $storageFolder = $storage.GetFolder
                if ($null -eq $storageFolder) { continue }
                $garmin = Find-ChildFolder $storageFolder 'GARMIN'
                if ($null -eq $garmin) { continue }
                $apps = Find-ChildFolder $garmin 'Apps'
                if ($null -eq $apps) { continue }
                $mtpTargets += [pscustomobject]@{ Folder = $apps; Name = $dev.Name; Storage = $storage.Name }
            }
        } catch { }
    }
} catch {
    if (-not $Detect) { Write-Warn 'Searching for portable devices (MTP) failed.' }
}

$total = $driveTargets.Count + $mtpTargets.Count

if ($Detect) {
    $list = @()
    foreach ($t in $driveTargets) {
        $list += [pscustomobject]@{ name = $t.Name.Trim(); kind = 'laufwerk'; model_ok = $null }
    }
    foreach ($t in $mtpTargets) {
        $list += [pscustomobject]@{ name = $t.Name; kind = 'mtp'; model_ok = [bool](Test-IsModel $t.Name) }
    }
    $result = [pscustomobject]@{ model = $Model; model_name = $ModelName; devices = @($list) }
    Write-Output ($result | ConvertTo-Json -Compress -Depth 4)
    exit 0
}
if ($total -eq 0) {
    Write-Err 'No Garmin watch with the folder GARMIN\Apps was found.'
    Write-Info 'Please check:'
    Write-Info ' - Is the watch connected with a DATA-capable USB cable (original Garmin cable)?'
    Write-Info ' - Is the watch switched on? Does it show the USB connection?'
    Write-Info ' - Does the watch appear in File Explorer under "This PC"?'
    Write-Info ' - Is Garmin Express open? Then close it and try again.'
    Show-ManualSteps
    exit 1
}
if ($total -gt 1) {
    Write-Warn "Several Garmin devices are connected. Please connect only the $ModelName."
    foreach ($t in $driveTargets) { Write-Info " - $($t.Name)" }
    foreach ($t in $mtpTargets)   { Write-Info " - $($t.Name)" }
    exit 1
}

if ($driveTargets.Count -eq 1) {
    $t = $driveTargets[0]
    Write-Ok "Found: drive $($t.Name)"
    $dest = Join-Path $t.Apps $AppFileName
    if (Test-Path -LiteralPath $dest) {
        Write-Info 'Photo Gallery is already installed on the watch.'
        if (-not (Ask-YesNo 'Replace it with the new version?')) { Write-Info 'Cancelled. Nothing was changed.'; exit 1 }
    }
    try {
        Copy-Item -LiteralPath $PrgPath -Destination $dest -Force
    } catch {
        Write-Err "Copying failed: $($_.Exception.Message)"
        Write-Info 'Is there enough free space on the watch? Is the cable plugged in firmly?'
        Show-ManualSteps
        exit 1
    }
    if ((Get-Item -LiteralPath $dest).Length -ne $localSize) {
        Write-Err 'The file on the watch does not have the expected size. Please try again.'
        exit 1
    }
    Write-Ok "Copied to $dest"
}
else {
    $t = $mtpTargets[0]
    Write-Ok "Found: $($t.Name)  ->  $($t.Storage)\GARMIN\Apps"
    if (-not (Test-IsModel $t.Name)) {
        Write-Warn "The device is called '$($t.Name)'. The app was built for the $ModelName only."
        if (-not (Ask-YesNo 'Copy anyway?')) { Write-Info 'Cancelled. Nothing was changed.'; exit 1 }
    }
    $apps = $t.Folder

    function Get-AppItem {
        foreach ($it in $apps.Items()) {
            if (($it.Name -ieq $AppFileName) -or ($it.Name -ieq $AppBaseName)) { return $it }
        }
        return $null
    }
    function Get-ItemSize($it) {
        try { $s = $it.ExtendedProperty('System.Size'); if ($null -ne $s) { return [int64]$s } } catch { }
        try { return [int64]$it.Size } catch { }
        return -1
    }

    $existing = Get-AppItem
    if ($null -ne $existing) {
        Write-Info 'Photo Gallery is already installed on the watch.'
        if (-not (Ask-YesNo 'Replace it with the new version?')) { Write-Info 'Cancelled. Nothing was changed.'; exit 1 }

        $moved = $false
        try {
            $backupDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'backup'
            New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
            foreach ($f in @($AppFileName, $AppBaseName)) {
                $old = Join-Path $backupDir $f
                if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Force }
            }
            Write-Info 'Moving the old version to the folder "backup" ...'
            $shell.NameSpace($backupDir).MoveHere($existing, 4 + 16)
            $moveDeadline = (Get-Date).AddSeconds(90)
            while ((Get-Date) -lt $moveDeadline) {
                Start-Sleep -Milliseconds 700
                if ($null -eq (Get-AppItem)) { $moved = $true; break }
            }
        } catch { }
        if ($moved) {
            Write-Info "Old version removed (backup: backup\$AppFileName)."
            $existing = $null
        } else {
            Write-Warn 'The old version could not be moved.'
            Write-Info 'Windows may ask whether to replace the file - please choose "Replace".'
        }
    }

    Write-Info 'Copying the app to the watch ... (do not unplug the cable)'
    try {
        $apps.CopyHere($PrgPath, 16)
    } catch {
        Write-Err "Copying failed: $($_.Exception.Message)"
        Show-ManualSteps
        exit 1
    }

    $ok = $false
    $deadline = (Get-Date).AddSeconds(180)
    $firstSeen = $null
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 2
        $it = Get-AppItem
        if ($null -eq $it) { continue }
        $size = Get-ItemSize $it
        if ($size -eq $localSize) {
            if ($null -eq $existing) { $ok = $true; break }
            if ($null -eq $firstSeen) { $firstSeen = Get-Date }
            if (((Get-Date) - $firstSeen).TotalSeconds -ge 8) { $ok = $true; break }
        }
        elseif ($size -lt 0) {
            if ($null -eq $firstSeen) { $firstSeen = Get-Date }
            if (((Get-Date) - $firstSeen).TotalSeconds -ge 10) { $ok = $true; break }
        }
    }
    if (-not $ok) {
        Write-Err 'After 3 minutes the file has still not fully arrived on the watch.'
        Write-Info 'If a Windows copy window is still open: wait until it has finished.'
        Write-Info 'Otherwise please install manually:'
        Show-ManualSteps
        exit 1
    }
    Write-Ok "Copied to $($t.Name)\$($t.Storage)\GARMIN\Apps\$AppFileName"
}

Write-Host ''
Write-Ok 'DONE - the app is on the watch.'
Write-Host ''
Write-Info 'Next steps:'
Write-Info ' 1. Unplug the watch (devices under "This PC" need no ejecting;'
Write-Info '    with a drive letter choose "Eject" first).'
Write-Info ' 2. The watch installs the app automatically when unplugged (takes a few seconds).'
Write-Info ' 3. Press START, find "Photo Gallery" in the list and open it.'
Write-Info '    If it is not visible: choose "Add" at the bottom of the list.'
exit 0
