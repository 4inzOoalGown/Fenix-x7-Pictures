================================================================================
  PHOTO GALLERY fuer Garmin Fenix 7X / 7X Solar  -  Anleitung
================================================================================

Eigene Fotos offline auf der Uhr ansehen - mit Zoom bis 4x und Verschieben
des Bildausschnitts, bedienbar mit den Tasten UND mit dem Touchscreen.
Kein Smartphone, kein WLAN, kein Konto noetig.
Die App ist nur fuer die eigene Uhr gedacht (nicht fuer den Connect IQ Store).

Standard-Zielgeraet: Fenix 7X (280 x 280 Pixel). Die Fenix 7X Solar und
7X Sapphire Solar verwenden dasselbe Connect-IQ-Geraeteprofil "fenix7x".
(NICHT fuer die Fenix 7X Pro - die hat ein eigenes Profil.) Fuer die normale Fenix 7
(260 x 260) in einstellungen.ini  geraet = fenix7  eintragen.


--------------------------------------------------------------------------------
 AM ALLEREINFACHSTEN: DAS WINDOWS-PROGRAMM
--------------------------------------------------------------------------------

 https://github.com/giudicea/fenix-x7-pictures/releases/latest
 -> Foto-Uploader-Setup.exe herunterladen, oeffnen, installieren.
 Python und Java sind enthalten. Beim ersten Start fuehrt ein Assistent durch
 die einmalige Einrichtung des Garmin Connect IQ SDK (Abschnitt 1.3).
 Meldet Windows "Der Computer wurde durch Windows geschuetzt":
 "Weitere Informationen" -> "Trotzdem ausfuehren".


--------------------------------------------------------------------------------
 AM EINFACHSTEN: DER FOTO-UPLOADER
--------------------------------------------------------------------------------

 Nach der einmaligen Vorbereitung (Abschnitt 1):

  1. FOTO_UPLOADER.bat doppelklicken. Die Oberflaeche oeffnet sich im
     Browser. Das schwarze Fenster offen lassen.
  2. Bilder in das Browserfenster ziehen (JPG, PNG, WEBP, HEIC).
     Reihenfolge: Bild mit der Maus an eine andere Stelle ziehen.
     Zum Ausprobieren: "Beispielbilder laden" (sieben Landschaften).
  3. Bild anklicken = Zuschneiden. Rechts erscheint sofort, wie das Bild
     auf der runden Uhr aussieht (mit den 64 Farben des Displays). Der
     gelbe Kreis zeigt, welcher Teil auf der Uhr sichtbar ist.
  4. Uhr mit dem USB-Kabel anstecken (oben rechts erscheint "Verbunden").
  5. "Auf die Uhr laden" klicken. Der Uploader erstellt die App und kopiert
     sie auf die Uhr. Ist die Uhr noch nicht angesteckt, wartet er darauf.
  6. Bei "Fertig": Kabel trennen, an der Uhr START -> "Photo Gallery".

  - Die Bilder landen im Ordner "photos" (mit Nummer vorne fuer die
    Reihenfolge, z. B. 03_Urlaub.jpg; die Nummer wird auf der Uhr nicht
    angezeigt).
  - Die Bildausschnitte stehen in photos\.zuschnitt.json; die Originalbilder
    werden nicht veraendert ("Ganzes Bild" macht den Zuschnitt rueckgaengig).
  - In der Bilderliste zeigt "Uhr-Ansicht" alle Bilder so, wie die Uhr sie
    anzeigt, "Original" die unveraenderten Fotos.
  - Unveraenderte Bilder und Einstellungen werden nicht neu erstellt,
    dann wird nur kopiert.
  - Die vorherige Version auf der Uhr wird in den Ordner "backup" verschoben.
  - Die wichtigsten Einstellungen (Uhrmodell, Zoom, ...) lassen sich direkt
    in der Oberflaeche aendern.
  - Die Abschnitte 2 und 3 (BUILD_APP.bat, INSTALL_APP.bat) beschreiben den
    alten Weg ohne Oberflaeche - er funktioniert weiterhin.


--------------------------------------------------------------------------------
 0. WICHTIG: WAS GETESTET WURDE UND WAS NICHT
--------------------------------------------------------------------------------

Dieses Projekt wurde in einer Umgebung OHNE Garmin SDK erstellt. Deshalb:

  NICHT gemacht:
  - Die App wurde NICHT mit dem Garmin-Compiler kompiliert.
  - Die App wurde NICHT im Garmin-Simulator und NICHT auf einer Uhr getestet.
  - Im ZIP ist deshalb KEINE fertige bin\PhotoGallery.prg enthalten.
  - INSTALL_APP.bat / install_app.ps1 konnten nicht unter Windows getestet werden.

  Getestet:
  - Bildverarbeitung mit 5, 10, 15 und 20 Bildern, Hoch-/Querformat,
    Panorama, Quadrat, transparente PNGs, sehr kleine Bilder.
  - Fehlerfaelle: leerer Ordner, beschaedigte/leere Dateien, zu viele Bilder,
    zu grosse App, falsche Einstellungen, fehlendes SDK, fehlendes Geraete-
    profil, Compiler-Fehlermeldungen (mit einem Platzhalter-Compiler).
  - Erzeugung des Developer Keys (4096-Bit-RSA, mit openssl geprueft).
  - Monkey-C-Quelltext: Syntaxpruefung mit einem unabhaengigen Monkey-C-Parser.
    (Das ersetzt NICHT den Garmin-Compiler - z. B. API-Pruefungen fehlen.)
  - Zoom und Touch: Die Logik der Uhr (Tasten, Antippen, Wischen, Ziehen)
    wurde in Python nachgebildet und mit 300'000 zufaelligen, gemischten
    Aktionen geprueft. Bei jedem Build werden ueber 9000 Bildausschnitte
    (auf dem Raster und frei gezogen) pixelgenau gegen das Original geprueft.
  - Die Touch-Gesten konnten NICHT auf echter Hardware oder im Simulator
    ausprobiert werden (siehe Abschnitt 4b).

  => Bitte nach dem ersten erfolgreichen BUILD_APP.bat die App zuerst mit
     TEST_SIMULATOR.bat im Simulator ausprobieren, dann auf die Uhr kopieren.


--------------------------------------------------------------------------------
 1. EINMALIGE VORBEREITUNG (ca. 20 Minuten)
--------------------------------------------------------------------------------

 1.1 Python installieren (fuer die Bildverarbeitung)
     - https://www.python.org/downloads/  ->  "Download Python 3.x"
     - Im Installer UNBEDINGT "Add python.exe to PATH" anhaken,
       dann "Install Now".
     - Das Bildpaket "Pillow" und das Paket "cryptography" (fuer den
       Developer Key) installiert BUILD_APP.bat beim ersten Start selbst
       (Internetverbindung noetig).

 1.2 Java installieren (der Garmin-Compiler ist ein Java-Programm)
     - z. B. "Eclipse Temurin" (kostenlos): https://adoptium.net/
       -> aktuelle LTS-Version fuer Windows x64 herunterladen.
     - Im Installer die Optionen "Add to PATH" und "Set JAVA_HOME" aktivieren.
     - Falls Java schon installiert ist, kann dieser Schritt entfallen.

 1.3 Garmin Connect IQ SDK installieren
     - https://developer.garmin.com/connect-iq/sdk/
     - Den "SDK Manager" fuer Windows herunterladen und starten.
     - Mit dem Garmin-Konto anmelden (dasselbe wie fuer Garmin Connect).
     - Bereich "SDK": die neueste Version herunterladen und als aktuelles
       SDK auswaehlen.
     - Bereich "Devices": nach "fenix 7X" suchen und GENAU dieses Geraet
       herunterladen (gilt auch fuer 7X Solar; nicht 7, 7S oder 7X Pro).
     - Den SDK Manager danach schliessen.

 1.4 Visual Studio Code / Monkey C Extension
     - Werden NICHT benoetigt. BUILD_APP.bat ruft den Compiler direkt auf.

 1.5 Developer Key
     - Garmin verlangt, dass jede App mit einem eigenen Schluessel signiert
       wird. BUILD_APP.bat erzeugt ihn beim ersten Mal automatisch:
           developer_key\developer_key.der
     - Diese Datei aufbewahren und nicht weitergeben. Wenn sie verloren geht,
       einfach neu erstellen lassen (die App dann einmal neu installieren).
     - Einen bereits vorhandenen Key (z. B. aus VS Code) kann man in
       einstellungen.ini unter  developer_key_pfad  eintragen.


--------------------------------------------------------------------------------
 2. APP ERSTELLEN
--------------------------------------------------------------------------------

 1. Den Ordner "photos" anlegen bzw. leeren (Beispielbilder liegen im
    Ordner "beispielbilder").
 2. Eigene Bilder hineinkopieren (PNG, auch JPG geht), z. B.
        bild01.png, bild02.png, ... bild15.png
    Die Reihenfolge auf der Uhr = alphabetische Reihenfolge der Dateinamen
    (bild2 kommt vor bild10).
 3. BUILD_APP.bat doppelklicken.
 4. Warten, bis "FERTIG - die App wurde erfolgreich erstellt" erscheint.
    Mit Zoom entstehen ueber 1000 Bilddateien; das Kompilieren kann daher
    einige Minuten dauern.

 Ergebnis:
    bin\PhotoGallery.prg      die fertige App
    vorschau\                 so sehen die Bilder auf dem runden Display aus
                              (00_uebersicht.png, 00_zoom_uebersicht.png)

 Was BUILD_APP.bat automatisch macht:
    - alle Bilder finden und sortieren, beschaedigte Dateien ueberspringen
    - Bilder passend zum runden Display verkleinern (Seitenverhaeltnis bleibt)
    - Transparenz schwarz fuellen, Farben fuer das 64-Farben-MIP-Display
      optimieren (Saettigung, Kontrast, Schaerfen, Dithering)
    - fuer jede Zoomstufe scharfe Bildausschnitte (Kacheln) aus dem
      ORIGINALFOTO berechnen
    - Garmin-Ressourcen und Programmdaten erzeugen
    - Developer Key erzeugen (einmalig)
    - App kompilieren und Groesse pruefen


--------------------------------------------------------------------------------
 3. APP AUF DIE UHR KOPIEREN
--------------------------------------------------------------------------------

 Automatisch:
  1. Uhr mit dem Original-USB-Kabel an den PC anschliessen.
     Garmin Express sollte geschlossen sein.
  2. INSTALL_APP.bat doppelklicken.
  3. Das Skript sucht die Uhr, prueft den Ordner GARMIN\Apps und kopiert
     PhotoGallery.prg. Fremde Dateien werden nie geloescht oder ueber-
     schrieben; eine aeltere PhotoGallery.prg wird nur nach Rueckfrage ersetzt.
  4. Wenn "FERTIG" erscheint: Kabel trennen. (Die Fenix 7X erscheint als
     "tragbares Geraet" ohne Laufwerksbuchstaben - dann ist kein
     "Auswerfen" noetig. Hat sie einen Laufwerksbuchstaben, vorher
     "Auswerfen" waehlen.)

 Manuell (falls das Skript die Uhr nicht findet):
  1. Uhr anschliessen, Datei-Explorer oeffnen, links "Dieser PC".
  2. "fenix 7X" oeffnen -> "Primary" bzw. "Interner Speicher" -> GARMIN -> Apps
  3. bin\PhotoGallery.prg in diesen Ordner Apps kopieren.
  4. Warten, bis Windows fertig kopiert hat, dann Kabel trennen.

 Auf der Uhr:
  - Nach dem Trennen installiert die Uhr die App (einige Sekunden).
  - START druecken, in der Liste "Photo Gallery" waehlen.
    Falls sie nicht sichtbar ist: ganz unten in der Liste "Hinzufuegen".


--------------------------------------------------------------------------------
 4. BEDIENUNG
--------------------------------------------------------------------------------

 Normale Ansicht:
    DOWN                    naechstes Bild (nach dem letzten wieder das erste)
    UP                      vorheriges Bild
    START                   vergroessern (Zoom-Modus mit 1,5x)
    UP gedrueckt halten     Menue: "Bildinfo ein/aus" (Name + Nummer z. B. 3/15)
                                   "Diashow starten/stoppen"
    BACK                    Galerie verlassen

 Zoom-Modus (unten steht z. B. "2x  Zoom +/-"):
    UP                      groesser (1,5x -> 2x -> 3x -> 4x)
    DOWN                    kleiner; unter 1,5x zurueck zur normalen Ansicht
    START                   umschalten:  Zoom  ->  Hoch/Runter  ->  Links/Rechts
                            "Hoch/Runter":  UP = nach oben,  DOWN = nach unten
                            "Links/Rechts": UP = nach links, DOWN = nach rechts
                            (Richtungen, in die das Bild nicht groesser ist als
                            das Display, werden uebersprungen.)
    Wischen (Touchscreen)   Ausschnitt in alle Richtungen verschieben
    BACK                    Zoom-Modus verlassen (zurueck zu 1x)

  - Beim Zoomen mit Tasten bleibt die Bildstelle in der Mitte erhalten.
  - Ein Verschiebe-Schritt mit den Tasten = halbe Displaybreite.
  - Beim Bildwechsel wird der Zoom immer auf 1x zurueckgesetzt.
  - Die Diashow pausiert, solange der Zoom-Modus aktiv ist.
  - Alles funktioniert mit den Tasten, der Touchscreen ist nur zusaetzlich.

 4b. TOUCHSCREEN
    Doppeltippen            auf die Stelle zoomen, die man sehen moechte:
                            jedes Doppeltippen eine Stufe groesser, die
                            angetippte Stelle kommt in die Mitte; bei der
                            groessten Stufe zurueck zur normalen Ansicht
    Antippen                Zoom-Schaltflaechen einblenden:
                               (-)   2x   (+)     unten im Display
    (+) antippen            vergroessern: 1x -> 1,5x -> 2x -> 3x -> 4x
    (-) antippen            verkleinern; bei 1x wieder normale Ansicht
                            (grau = in diese Richtung geht es nicht weiter)
    Antippen daneben        Schaltflaechen sofort ausblenden
    automatisch             nach 3 Sekunden ohne Beruehrung ausgeblendet
                            (einstellbar: touch_ausblenden_sekunden)
    Wischen nach links      naechstes Bild         (in der normalen Ansicht)
    Wischen nach rechts     vorheriges Bild        (in der normalen Ansicht)
    Ziehen mit dem Finger   Ausschnitt im vergroesserten Bild verschieben;
                            das Bild folgt dem Finger pixelgenau
    Wischen im Zoom         Ausschnitt um eine halbe Displaybreite
                            verschieben (Ersatz, falls die Uhr kein Ziehen
                            meldet)

  - Zoomen mit zwei Fingern (Spreizen) gibt es nicht: Garmin-Uhren melden
    keine Mehrfinger-Gesten an Apps. Doppeltippen ersetzt das.
  - Tasten und Touch koennen beliebig gemischt werden. Ein Tastendruck
    blendet die Schaltflaechen aus und richtet den Ausschnitt wieder auf
    das Kachelraster aus (spart Speicher, siehe Abschnitt 5).
  - Keine Animationen, keine Vibration.
  - Der Touchscreen muss in den Systemeinstellungen der Uhr eingeschaltet
    sein. Ist er aus, funktionieren die Tasten wie gewohnt.

  Verwendete Connect-IQ-Touch-Funktionen (InputDelegate):
    onTap   (Antippen und Doppeltippen)      seit API 1.0
    onSwipe (Wischen, 4 Richtungen)          seit API 1.0
    onDrag  (Ziehen: Start/Bewegung/Ende)    seit API 3.3
  Die Fenix 7X unterstuetzt diese API-Stufen; die App verlangt deshalb
  mindestens API 3.3 (manifest.xml). Ohne SDK konnte ich nicht pruefen, wie
  haeufig die Uhr Zieh-Ereignisse meldet. Falls das Ziehen ruckelt oder
  nicht reagiert: Schaltflaechen, Wischen im Zoom und Tasten funktionieren
  unabhaengig davon.


--------------------------------------------------------------------------------
 5. WIE DER ZOOM FUNKTIONIERT (technischer Hintergrund)
--------------------------------------------------------------------------------

 Pruefung "echter" Zoom auf der Uhr:
  - Verschieben ist mit den Garmin-APIs direkt moeglich: Dc.drawBitmap()
    zeichnet ein Bild auch mit negativen Koordinaten, das Display schneidet
    den Rest ab.
  - Echtes Vergroessern zur Laufzeit ist fuer diesen Zweck ungeeignet:
    Ein Bild in Displaygroesse enthaelt nicht mehr Details - 4x vergroessert
    waeren es nur grobe Pixelbloecke (unscharf). Fuer ein scharfes 4x-Bild
    muesste ein Bild von etwa 1100 x 1100 Pixeln komplett geladen werden;
    das passt nicht sinnvoll in den Speicher einer Watch-App. Neuere SDKs
    haben zwar Skalier-Funktionen, ihre Verfuegbarkeit auf der 7X konnte
    ohne SDK nicht geprueft werden - deshalb werden sie nicht verwendet.

 Umgesetzte Loesung: vorab erzeugte Zoomstufen in Kacheln
  - BUILD_APP.bat rechnet jede Zoomstufe aus dem Originalfoto (scharf) und
    zerlegt sie in Kacheln mit halber Displaygroesse (140 x 140 Pixel).
  - Die Uhr laedt immer nur die sichtbaren Kacheln:
      Tasten / Schaltflaechen: hoechstens 2 x 2 = 4 Kacheln, so viel wie
        EIN Vollbild (ca. 77 KB).
      Ziehen mit dem Finger: Der Ausschnitt liegt dann frei zwischen den
        Kacheln, hoechstens 3 x 3 = 9 Kacheln (ca. 172 KB). Der naechste
        Tastendruck richtet ihn wieder am Raster aus (zurueck auf 4).
    Beim Verschieben werden noch sichtbare Kacheln weiterverwendet, nur neue
    werden geladen. Nicht mehr sichtbare Kacheln werden VOR dem Laden neuer
    freigegeben.
  - Die Uhr verwendet nur WatchUi.loadResource() und Dc.drawBitmap() -
    dieselben Grundfunktionen wie fuer die normale Anzeige.
  - Schaerfe-Grenze: Ein Foto kann nicht schaerfer werden als das Original.
    Hat ein Bild wenig Pixel (z. B. 800 x 600), werden die hohen Zoomstufen
    weich. BUILD_APP.bat weist darauf hin ("Original zu klein ...").
    Fuer 4x sollte ein Foto mindestens ca. 1200 Pixel breit sein.


--------------------------------------------------------------------------------
 6. SPEICHER UND APP-GROESSE
--------------------------------------------------------------------------------

  - Arbeitsspeicher auf der Uhr: immer nur 1 Bild bzw. 4 Zoomkacheln
    (beim Ziehen mit dem Finger hoechstens 9) geladen.
    Beim Oeffnen eines Menues und beim Verlassen werden alle Bilder frei-
    gegeben.
  - Die Speichergrenze fuer Watch-Apps liest BUILD_APP.bat aus dem
    installierten Geraeteprofil des SDK und zeigt sie an.
  - App-Groesse: Zoomkacheln brauchen viel Platz. Mit 15 Fotos und den
    Zoomstufen 1,5x / 2x / 3x / 4x rechnet das Skript mit ca. 8 - 10 MB.
  - Ein offizieller Garmin-Hoechstwert fuer die Dateigroesse einer selbst
    installierten App ist mir nicht bekannt und konnte ohne Zugriff auf
    die Garmin-Dokumentation nicht geprueft werden. "max_app_kb" in
    einstellungen.ini (Standard 24576 KB = 24 MB) ist daher ein SELBST
    GEWAEHLTER Sicherheitswert, kein Garmin-Grenzwert.
  - Falls die Uhr die App nicht installiert oder nicht startet, die App
    verkleinern (in dieser Reihenfolge ausprobieren):
       zoom_stufen = 1.5, 2, 3        (spart ca. 50 %)
       weniger Fotos
       zoom = nein                    (15 Fotos: nur noch ca. 0,4 MB)


--------------------------------------------------------------------------------
 7. EINSTELLUNGEN (einstellungen.ini, mit Editor oeffnen)
--------------------------------------------------------------------------------

    geraet            fenix7x (Standard) oder fenix7
    zoom              ja / nein
    zoom_stufen       1.5, 2, 3, 4   (hoechstens 6 Stufen, max. 6x)
    anpassung         kreis  = ganzes Bild sichtbar (Standard)
                      mittel = groesser, Ecken leicht abgeschnitten
                      voll   = maximal gross, Ecken abgeschnitten
    max_bilder        15
    hochskalieren     kleine Bilder vergroessern (ja/nein)
    dithering         ja fuer Fotos, nein fuer Grafiken/Text
    farbsaettigung    1.2   (MIP-Displays wirken sonst blass)
    kontrast          1.05
    schaerfen         ja
    diashow_sekunden  5
    info_beim_start   nein
    touch_ausblenden_sekunden  3   (0 = nur durch Antippen ausblenden)
    max_app_kb        24576 (siehe Abschnitt 6)
    sdk_pfad          nur falls das SDK nicht gefunden wird
    developer_key_pfad nur fuer einen bereits vorhandenen Key

 Nach jeder Aenderung BUILD_APP.bat erneut starten.


--------------------------------------------------------------------------------
 8. BILDER SPAETER AUSTAUSCHEN
--------------------------------------------------------------------------------

 Mit dem Foto-Uploader: FOTO_UPLOADER.bat starten, Bilder entfernen bzw.
 hinzufuegen, "Auf die Uhr laden" klicken.

 Ohne Oberflaeche:
 1. Bilder im Ordner "photos" ersetzen, hinzufuegen oder loeschen.
 2. BUILD_APP.bat starten.
 3. INSTALL_APP.bat starten (ersetzt die alte Version nach Rueckfrage).
 Die App-ID bleibt gleich, die Uhr ersetzt also die bisherige Galerie.


--------------------------------------------------------------------------------
 9. FEHLERBEHEBUNG
--------------------------------------------------------------------------------

 "Python wurde nicht gefunden"
     -> Abschnitt 1.1. Beim Installieren "Add python.exe to PATH" anhaken.
        Oeffnet sich der Microsoft Store: Python ist nicht installiert.

 "Pillow / cryptography konnte nicht installiert werden"
     -> Internetverbindung pruefen, dann in der Eingabeaufforderung:
            py -m pip install Pillow cryptography

 "Im Ordner 'photos' wurde kein Bild gefunden"
     -> PNG- oder JPG-Dateien in den Ordner photos kopieren.

 "... wird uebersprungen: Die Datei ist beschaedigt"
     -> Bild in einem Bildprogramm oeffnen und neu als PNG speichern.

 "Zu viele Bilder"
     -> Nur die ersten 15 (alphabetisch) werden verwendet. Mehr erlaubt
        max_bilder, macht die App aber groesser.

 "Die App waere etwa ... gross"
     -> Abschnitt 6.

 "Das Garmin Connect IQ SDK wurde nicht gefunden"
     -> Abschnitt 1.3. Ggf. Pfad in einstellungen.ini unter sdk_pfad.

 "Das Geraeteprofil 'fenix7x' ist nicht installiert"
     -> SDK Manager -> Devices -> "fenix 7X" herunterladen.

 "Java wurde nicht gefunden" / Kompilieren schlaegt sofort fehl
     -> Abschnitt 1.2, danach PC neu starten.

 "Problem mit dem Developer Key"
     -> Ordner developer_key umbenennen (z. B. developer_key_alt) und
        BUILD_APP.bat erneut starten. Danach App neu auf die Uhr kopieren.

 "Eine verwendete Garmin-Funktion ist ... nicht verfuegbar"
     -> SDK im SDK Manager aktualisieren und das Geraeteprofil neu laden.
        Bleibt der Fehler: die Compiler-Meldung (Zeilen mit "|") notieren.

 "Kompilieren fehlgeschlagen" (andere Ursache)
     -> Die Original-Meldung steht in den Zeilen mit "|".

 INSTALL_APP.bat findet die Uhr nicht
     -> Original-Kabel verwenden (manche Kabel laden nur), Garmin Express
        schliessen, Uhr neu anschliessen, oder manuell kopieren (Abschnitt 3).

 Kopieren schlaegt fehl
     -> Freien Speicher auf der Uhr pruefen, Kabel fest einstecken,
        manuell kopieren.

 Touch reagiert nicht
     -> Touchscreen in den Systemeinstellungen der Uhr einschalten.
     -> Einmal antippen: erscheinen die Schaltflaechen (-) und (+)?
     -> Die Tasten funktionieren immer, auch ohne Touch.

 Wischen nach rechts beendet die App statt das Bild zu wechseln
     -> Dann gibt die Uhr diese Geste nicht an die App weiter.
        Bitte melden; Bildwechsel weiter mit UP/DOWN oder Wischen nach links.

 App erscheint nicht auf der Uhr / startet nicht / zeigt "IQ!"-Symbol
     -> Zuerst mit TEST_SIMULATOR.bat im Simulator pruefen.
     -> App-Groesse reduzieren (Abschnitt 6).
     -> Pruefen, dass in einstellungen.ini das richtige Modell steht.
     -> Absturzdetails: Die Uhr kann einen Fehlerbericht in
        GARMIN\Apps\LOGS schreiben (Datei CIQ_LOG.*). Falls der Ordner
        LOGS fehlt, kann man ihn anlegen; nach dem naechsten Absturz
        nachsehen.


--------------------------------------------------------------------------------
 10. TEST IM SIMULATOR (empfohlen vor dem ersten Kopieren)
--------------------------------------------------------------------------------

 1. BUILD_APP.bat erfolgreich ausfuehren.
 2. TEST_SIMULATOR.bat doppelklicken. Der Garmin-Simulator startet und
    laedt die App fuer die Fenix 7X.
 3. Mit der Maus auf die Knoepfe der abgebildeten Uhr klicken.
    Touch im Simulator: Klicken = Antippen, mit gedrueckter Maustaste
    ziehen = Ziehen bzw. Wischen.
    Bitte pruefen: Wischen links/rechts, (+)/(-), Ziehen im Zoom, BACK.
 4. Speicherverbrauch: Simulator-Menue "File" -> "View Memory".


--------------------------------------------------------------------------------
 11. DATEIEN IM PROJEKT
--------------------------------------------------------------------------------

    FOTO_UPLOADER.bat        Foto-Uploader mit Oberflaeche (Doppelklick)
    BUILD_APP.bat            App erstellen (Doppelklick)
    INSTALL_APP.bat          App auf die Uhr kopieren (Doppelklick)
    TEST_SIMULATOR.bat       App im Garmin-Simulator testen
    einstellungen.ini        Einstellungen
    README_DE.txt            diese Anleitung
    photos\                  HIER die eigenen Bilder hinein
    beispielbilder\          sieben Beispielbilder (Landschaften)
    vorschau\                Vorschau der Display-Darstellung (wird erzeugt)
    bin\                     fertige App PhotoGallery.prg (wird erzeugt)
    developer_key\           eigener Signatur-Schluessel (wird erzeugt)
    manifest.xml             App-Beschreibung (Geraet, App-ID)
    monkey.jungle            Projektdatei fuer den Garmin-Compiler
    source\                  Programmcode (Monkey C)
       PhotoGalleryApp.mc      Start der App
       GalleryView.mc          Anzeige, Zoom, Verschieben, Touch, Diashow
       GalleryDelegate.mc      Tasten- und Touch-Ereignisse, Menue
       PhotoData.mc            WIRD AUTOMATISCH ERZEUGT (Bildliste, Zoomdaten)
    resources\               Texte, Icon und (automatisch erzeugt) Bilder
    tools\build.py           Bildverarbeitung und Build
    tools\install_app.ps1    Kopieren auf die Uhr (wird von INSTALL_APP.bat
                             gestartet)
    tools\uploader.py        Foto-Uploader (lokaler Webserver, nur 127.0.0.1)
    tools\uploader.html      Oberflaeche des Foto-Uploaders
    tools\icon_master.png    Vorlage fuer das App-Icon
    backup\                  vorherige Version von der Uhr (wird erzeugt)
    LICENSE                  Lizenz (MIT)
