# Photo Gallery - Installation auf der Garmin Fenix 7X (bzw. dem in einstellungen.ini gewählten Modell)
#
# Kopiert bin\PhotoGallery.prg in den Ordner GARMIN\Apps der Uhr.
# - Unterstützt Uhren mit Laufwerksbuchstaben (USB-Massenspeicher) und
#   Uhren, die als "tragbares Gerät" (MTP) erscheinen - so meldet sich die Fenix 7X.
# - Löscht oder überschreibt KEINE fremden Dateien. Nur eine ältere
#   PhotoGallery.prg wird - nach Rückfrage - ersetzt.

param(
    [Parameter(Mandatory = $true)][string]$PrgPath
)

$ErrorActionPreference = 'Stop'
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
    while ($true) {
        $a = Read-Host "  $Question (J/N)"
        if ($a -match '^\s*[jJyY]') { return $true }
        if ($a -match '^\s*[nN]')   { return $false }
    }
}

# Zielmodell aus einstellungen.ini lesen (Standard: fenix7x)
$Model = 'fenix7x'
try {
    $ini = Join-Path (Split-Path -Parent $PSScriptRoot) 'einstellungen.ini'
    foreach ($line in (Get-Content -LiteralPath $ini -Encoding UTF8)) {
        if ($line -match '^\s*geraet\s*=\s*([A-Za-z0-9 ]+)') { $Model = ($Matches[1] -replace '\s', '').ToLower() }
    }
} catch { }
$ModelName = if ($Model -eq 'fenix7') { 'Fenix 7' } else { 'Fenix 7X' }

function Test-IsModel([string]$Name) {
    # Geräte heissen z. B. "fēnix 7X" (mit Sonderzeichen) oder "fenix 7X Solar"
    if ($Model -eq 'fenix7') {
        return ($Name -match 'f.nix\s*7(\s|$)') -and ($Name -notmatch 'f.nix\s*7\s*(s|x|pro)\b')
    }
    return ($Name -match 'f.nix\s*7\s*x\b') -and ($Name -notmatch 'pro')
}

# ---------------------------------------------------------------- Prüfungen
if (-not (Test-Path -LiteralPath $PrgPath -PathType Leaf)) {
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

# ------------------------------------------- Variante 1: Laufwerksbuchstabe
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

# ------------------------------------------- Variante 2: MTP-Gerät (Fenix 7 / 7X)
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
    Write-Warn 'Die Suche nach tragbaren Geräten (MTP) ist fehlgeschlagen.'
}

$total = $driveTargets.Count + $mtpTargets.Count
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

# ------------------------------------------------------------- Kopieren
if ($driveTargets.Count -eq 1) {
    # ---------- Laufwerk mit Buchstaben ----------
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
    # ---------- MTP-Gerät ----------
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
        Write-Info 'Windows fragt eventuell nochmals nach, ob die Datei ersetzt werden soll - bitte bestätigen.'
    }

    Write-Info 'Kopiere die App auf die Uhr ... (bitte das Kabel nicht trennen)'
    try {
        # 16 = "Ja, alle" bei Rückfragen; MTP-Geräte zeigen ggf. trotzdem ein Fenster.
        $apps.CopyHere($PrgPath, 16)
    } catch {
        Write-Err "Kopieren fehlgeschlagen: $($_.Exception.Message)"
        Show-ManualSteps
        exit 1
    }

    # CopyHere arbeitet im Hintergrund: warten, bis die Datei vollständig auf der Uhr ist.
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
            # Beim Ersetzen kann die alte Datei gleich gross sein: etwas länger warten.
            if ($null -eq $firstSeen) { $firstSeen = Get-Date }
            if (((Get-Date) - $firstSeen).TotalSeconds -ge 8) { $ok = $true; break }
        }
        elseif ($size -lt 0) {
            # Grösse auf diesem Gerät nicht lesbar: vorhandene Datei + Wartezeit genügt.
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
