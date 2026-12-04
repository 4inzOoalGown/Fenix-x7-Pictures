# Photo Gallery - App auf die Uhr kopieren

param(
    [string]$PrgPath = '',
    [switch]$Yes,
    [switch]$Detect
)

$ErrorActionPreference = 'Stop'
if ($Yes -or $Detect) {
    try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
}
$AppFileName = 'PhotoGallery.prg'

function Write-Info([string]$Text)  { Write-Host "  $Text" }
function Write-Ok([string]$Text)    { Write-Host "  $Text" -ForegroundColor Green }
function Write-Warn([string]$Text)  { Write-Host "  WARNUNG: $Text" -ForegroundColor Yellow }
function Write-Err([string]$Text)   { Write-Host "  FEHLER: $Text" -ForegroundColor Red }

function Show-ManualSteps {
    Write-Host ''
    Write-Host '  So installierst du die App von Hand:' -ForegroundColor Cyan
    Write-Host '   1. Uhr mit dem USB-Kabel an den PC anschliessen (Uhr entsperrt lassen).'
    Write-Host '   2. Datei-Explorer öffnen und links auf "Dieser PC" klicken.'
    Write-Host '   3. Die Uhr ("fenix 7X") doppelklicken, dann "Primary" bzw. "Interner Speicher".'
    Write-Host '   4. Den Ordner GARMIN und darin den Ordner Apps öffnen.'
    Write-Host "   5. Diese Datei hineinkopieren:"
    Write-Host "        $PrgPath"
    Write-Host '   6. Warten, bis Windows das Kopieren beendet hat, dann das Kabel trennen.'
    Write-Host '   7. An der Uhr: START drücken und in der Liste "Photo Gallery" wählen.'
    Write-Host ''
}

function Ask-YesNo([string]$Question) {
    if ($Yes) { Write-Host "  $Question -> Ja (automatisch)"; return $true }
    while ($true) {
        $a = Read-Host "  $Question (J/N)"
        if ($a -match '^\s*[jJyY]') { return $true }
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
        Write-Err "Die App-Datei wurde nicht gefunden: $PrgPath"
        Write-Info 'Bitte zuerst BUILD_APP.bat ausführen.'
        exit 1
    }
    $localSize = (Get-Item -LiteralPath $PrgPath).Length
    if ($localSize -le 0) {
        Write-Err 'Die App-Datei ist leer. Bitte BUILD_APP.bat erneut ausführen.'
        exit 1
    }
    Write-Info ("App-Datei: {0} ({1:N0} KB)" -f $PrgPath, ($localSize / 1KB))
    Write-Info 'Suche die Uhr ...'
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
    if (-not $Detect) { Write-Warn 'Die Suche nach tragbaren Geräten (MTP) ist fehlgeschlagen.' }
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
    Write-Err 'Es wurde keine Garmin-Uhr mit dem Ordner GARMIN\Apps gefunden.'
    Write-Info 'Prüfe bitte:'
    Write-Info ' - Ist die Uhr mit einem DATEN-fähigen USB-Kabel angeschlossen (Original-Garmin-Kabel)?'
    Write-Info ' - Ist die Uhr eingeschaltet? Zeigt sie die USB-Verbindung an?'
    Write-Info ' - Erscheint die Uhr im Datei-Explorer unter "Dieser PC"?'
    Write-Info ' - Ist Garmin Express geöffnet? Dann bitte schliessen und erneut versuchen.'
    Show-ManualSteps
    exit 1
}
if ($total -gt 1) {
    Write-Warn "Es sind mehrere Garmin-Geräte angeschlossen. Bitte nur die $ModelName anschliessen."
    foreach ($t in $driveTargets) { Write-Info " - $($t.Name)" }
    foreach ($t in $mtpTargets)   { Write-Info " - $($t.Name)" }
    exit 1
}

if ($driveTargets.Count -eq 1) {
    $t = $driveTargets[0]
    Write-Ok "Gefunden: Laufwerk $($t.Name)"
    $dest = Join-Path $t.Apps $AppFileName
    if (Test-Path -LiteralPath $dest) {
        Write-Info 'Auf der Uhr ist bereits eine Photo Gallery installiert.'
        if (-not (Ask-YesNo 'Durch die neue Version ersetzen?')) { Write-Info 'Abgebrochen. Es wurde nichts verändert.'; exit 1 }
    }
    try {
        Copy-Item -LiteralPath $PrgPath -Destination $dest -Force
    } catch {
        Write-Err "Kopieren fehlgeschlagen: $($_.Exception.Message)"
        Write-Info 'Ist auf der Uhr genug freier Speicher? Ist das Kabel fest eingesteckt?'
        Show-ManualSteps
        exit 1
    }
    if ((Get-Item -LiteralPath $dest).Length -ne $localSize) {
        Write-Err 'Die Datei auf der Uhr hat nicht die erwartete Grösse. Bitte erneut versuchen.'
        exit 1
    }
    Write-Ok "Kopiert nach $dest"
}
else {
    $t = $mtpTargets[0]
    Write-Ok "Gefunden: $($t.Name)  ->  $($t.Storage)\GARMIN\Apps"
    if (-not (Test-IsModel $t.Name)) {
        Write-Warn "Das Gerät heisst '$($t.Name)'. Die App wurde nur für die $ModelName erstellt."
        if (-not (Ask-YesNo 'Trotzdem kopieren?')) { Write-Info 'Abgebrochen. Es wurde nichts verändert.'; exit 1 }
    }
    $apps = $t.Folder

    function Get-AppItem {
        foreach ($it in $apps.Items()) {
            if (($it.Name -ieq $AppFileName) -or ($it.Name -ieq 'PhotoGallery')) { return $it }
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
        Write-Info 'Auf der Uhr ist bereits eine Photo Gallery installiert.'
        if (-not (Ask-YesNo 'Durch die neue Version ersetzen?')) { Write-Info 'Abgebrochen. Es wurde nichts verändert.'; exit 1 }

        $moved = $false
        try {
            $backupDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'backup'
            New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
            foreach ($f in @('PhotoGallery.prg', 'PhotoGallery')) {
                $old = Join-Path $backupDir $f
                if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Force }
            }
            Write-Info 'Alte Version wird als Sicherung in den Ordner "backup" verschoben ...'
            $shell.NameSpace($backupDir).MoveHere($existing, 4 + 16)
            $moveDeadline = (Get-Date).AddSeconds(90)
            while ((Get-Date) -lt $moveDeadline) {
                Start-Sleep -Milliseconds 700
                if ($null -eq (Get-AppItem)) { $moved = $true; break }
            }
        } catch { }
        if ($moved) {
            Write-Info 'Alte Version entfernt (Sicherung: backup\PhotoGallery.prg).'
            $existing = $null
        } else {
            Write-Warn 'Die alte Version konnte nicht verschoben werden.'
            Write-Info 'Windows fragt eventuell gleich, ob die Datei ersetzt werden soll - bitte "Ersetzen" wählen.'
        }
    }

    Write-Info 'Kopiere die App auf die Uhr ... (bitte das Kabel nicht trennen)'
    try {
        $apps.CopyHere($PrgPath, 16)
    } catch {
        Write-Err "Kopieren fehlgeschlagen: $($_.Exception.Message)"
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
        Write-Err 'Die Datei ist nach 3 Minuten noch nicht vollständig auf der Uhr angekommen.'
        Write-Info 'Falls noch ein Windows-Kopierfenster offen ist: warten, bis es fertig ist.'
        Write-Info 'Sonst bitte die manuelle Installation verwenden:'
        Show-ManualSteps
        exit 1
    }
    Write-Ok "Kopiert nach $($t.Name)\$($t.Storage)\GARMIN\Apps\$AppFileName"
}

Write-Host ''
Write-Ok 'FERTIG - die App ist auf der Uhr.'
Write-Host ''
Write-Info 'Nächste Schritte:'
Write-Info ' 1. Uhr vom Kabel trennen (bei "Dieser PC"-Geräten ist kein Auswerfen nötig;'
Write-Info '    bei einem Laufwerksbuchstaben vorher "Auswerfen" wählen).'
Write-Info ' 2. Die Uhr installiert die App beim Trennen automatisch (kann einige Sekunden dauern).'
Write-Info ' 3. START drücken, in der Liste "Photo Gallery" suchen und öffnen.'
Write-Info '    Falls nicht sichtbar: ganz unten in der Liste "Hinzufügen" wählen.'
exit 0
