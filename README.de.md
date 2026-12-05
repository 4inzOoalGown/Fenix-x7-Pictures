[English](README.md) · **Deutsch** · [Español](README.es.md) · [Français](README.fr.md)

# Fenix 7 / 7X Pictures – Fotogalerie für Garmin-Uhren

> **Status (4. Dezember 2026, Version 1.5.0):** Dieses Projekt ist fertig und wird nicht mehr aktiv weiterentwickelt. Die aktuelle Version funktioniert und bleibt verfügbar. Fragen in den Discussions sind willkommen, Antworten oder Korrekturen können aber nicht versprochen werden.

Eigene Fotos **offline** auf der Garmin Fenix 7 / 7X ansehen, mit Zoom bis 4× und Verschieben
per Tasten oder Touchscreen. Du brauchst dafür kein Smartphone, kein WLAN und kein Konto auf der Uhr.

Die Bilder kommen mit dem **Foto-Uploader** auf die Uhr:
1. Uhr per USB anstecken.
2. Bilder ins Fenster ziehen und bei Bedarf zuschneiden.
3. „Auf die Uhr laden“ klicken.

![Foto-Uploader: Bilder so, wie die Uhr sie zeigt](docs/screenshot.png)

![Zuschneiden mit Live-Vorschau der Uhr](docs/crop.png)

## Download und Installation (Windows)

1. Unter **[Releases](https://github.com/4inzOoalGown/fenix-x7-pictures/releases/latest)** die Datei **`Foto-Uploader-Setup.exe`** herunterladen und öffnen.
2. Meldet Windows „Der Computer wurde durch Windows geschützt“: auf **Weitere Informationen** und dann auf **Trotzdem ausführen** klicken. Die Meldung kommt, weil das Programm nicht kostenpflichtig signiert ist.
3. Installieren. Administratorrechte sind nicht nötig, Python und Java sind schon enthalten.
4. **Foto-Uploader** über das Desktop-Symbol starten. Beim ersten Mal führt ein Assistent durch die einmalige Einrichtung des kostenlosen Garmin Connect IQ SDK. Das dauert etwa 10 Minuten und braucht ein Garmin-Konto. Garmin erlaubt nicht, das SDK mitzuliefern.

Danach: Uhr per USB anstecken, Bilder hineinziehen, **Auf die Uhr laden** klicken.

Das Programm und die Texte auf der Uhr gibt es auf **Deutsch, Englisch, Spanisch und Französisch**. Die Sprache richtet sich nach Windows und lässt sich oben rechts umstellen.

## Portable Version (USB-Stick)

1. **`Foto-Uploader-portable.zip`** unter [Releases](https://github.com/4inzOoalGown/fenix-x7-pictures/releases/latest) herunterladen und auf einen USB-Stick entpacken.
2. **`Foto-Uploader.exe`** vom Stick starten. Bilder, Archiv, Einstellungen und der Developer Key werden auf dem Stick gespeichert.
3. Damit es auch an PCs ohne Garmin-Einrichtung funktioniert: an einem PC mit eingerichtetem Garmin SDK **Einstellungen → Portable Version** öffnen und **Garmin SDK in den Programmordner kopieren** klicken (einmalig, ca. 300–700 MB). Danach läuft der Stick an jedem Windows-PC.

Das Garmin SDK nur für dich selbst kopieren – einen Stick oder Ordner mit dem SDK bitte nicht weitergeben.

## Funktionen

- **Foto-Uploader** (Windows, eigenes Fenster):
  - Bilder per Drag & Drop hinzufügen, sortieren und entfernen. Unterstützt werden JPG, PNG, WEBP und HEIC.
  - **Uhr-Ansicht:** Jedes Bild wird so angezeigt, wie es auf dem runden Display mit seinen 64 Farben aussieht.
  - **Zuschneiden** mit Live-Vorschau der Uhr. Der gelbe Kreis zeigt, was auf der Uhr sichtbar ist. Das Original bleibt unverändert.
  - Sieben Beispielbilder zum Ausprobieren, per Knopfdruck geladen.
  - **Archiv:** Entfernte Bilder landen mit ihrem Zuschnitt im Archiv – zurückholen oder endgültig löschen.
  - Erkennt automatisch, ob die Uhr per USB angeschlossen ist, und warnt bei einem falschen Modell.
  - Ein Klick verarbeitet die Bilder, baut die App und kopiert sie auf die Uhr.
  - Ist die Uhr noch nicht angesteckt, wartet das Programm, bis sie erkannt wird.
  - Haben sich Bilder und Einstellungen nicht geändert, wird nicht neu gebaut, sondern sofort kopiert.
  - Die vorherige Version wird automatisch in `backup\` gesichert.
- **Zifferblatt „Photo Face“:** dein Bild als Zifferblatt mit Uhrzeit, Datum, Akku, Schritten, Puls oder eigenem Text – alles am PC an- und abschaltbar und sortierbar. In Farbe, Graustufen oder kontrastreichem Schwarz-Weiß, als festes Bild oder Diashow mit einstellbarem Wechsel.
- **App auf der Uhr:**
  - Bilder durchblättern mit UP/DOWN oder Wischen.
  - Zoom 1× bis 4×: Die Zoomstufen werden aus den Originalfotos berechnet und sind deshalb scharf.
  - **Doppeltippen** zoomt auf die angetippte Stelle. Daneben gibt es die Tasten +/− am Display und START/UP/DOWN.
  - Bildausschnitt verschieben mit Tasten, Wischen oder Ziehen mit dem Finger.
  - Diashow und Bildinfo.
  - Bildaufbereitung für das 64-Farben-MIP-Display: Sättigung, Kontrast, Schärfen, Dithering.

## Unterstützte Uhren

| Modell | Einstellung |
|---|---|
| Fenix 7X, 7X Solar, 7X Sapphire Solar | `fenix7x` (Standard) |
| Fenix 7, 7 Solar, 7 Sapphire Solar | `fenix7` |

Nicht unterstützt: Fenix 7S und die Pro-Modelle, die eigene Geräteprofile haben.

## Bedienung auf der Uhr

| | Tasten | Touchscreen |
|---|---|---|
| Nächstes / vorheriges Bild | DOWN / UP | nach links / rechts wischen |
| Vergrößern | START, dann UP | doppeltippen (zoomt auf die Stelle) oder (+) |
| Verkleinern | DOWN (unter 1,5× zurück zur Normalansicht) | (−), oder doppeltippen bei größter Stufe |
| Ausschnitt verschieben | START wechselt zu Hoch/Runter bzw. Links/Rechts | mit dem Finger ziehen oder wischen |
| Zurück zur Normalansicht | BACK | |
| Bildinfo, Diashow | UP gedrückt halten | |

Zoomen mit zwei Fingern ist nicht möglich, weil Garmin-Uhren keine Mehrfinger-Gesten an Apps weitergeben.

## Ohne Installationsprogramm (für Entwickler, einmalig ca. 20 Minuten)

1. **Python 3** von [python.org](https://www.python.org/downloads/) installieren. Dabei **„Add python.exe to PATH“** anhaken.
2. **Java** installieren, z. B. [Eclipse Temurin](https://adoptium.net/). Dabei „Add to PATH“ und „Set JAVA_HOME“ anhaken.
3. **Garmin Connect IQ SDK** einrichten: den [SDK Manager](https://developer.garmin.com/connect-iq/sdk/) installieren, darin das neueste SDK und unter „Devices“ dein Uhrmodell herunterladen, z. B. *fenix 7X*.
4. Dieses Projekt herunterladen: grüner Knopf **Code → Download ZIP**, danach entpacken.
5. **`FOTO_UPLOADER.bat`** doppelklicken. Die Oberfläche öffnet sich im Browser, das schwarze Fenster offen lassen.

Die Pakete Pillow und cryptography sowie den Signatur-Schlüssel (Developer Key) richtet das Programm beim ersten Start selbst ein.
`BUILD_APP.bat`, `INSTALL_APP.bat` und `TEST_SIMULATOR.bat` funktionieren weiterhin ohne Oberfläche.
Die erste Erstellung mit Zoom dauert einige Minuten, mit „bis 2×“ oder „kein Zoom“ geht es deutlich schneller.
Alle Einstellungen, Fehlerbehebung und technische Details: [Handbuch](docs/manual.de.md).

## Wie es funktioniert

Connect-IQ-Apps können keine beliebigen Bilddateien vom Speicher der Uhr lesen. Deshalb werden die Fotos beim
Erstellen als Ressourcen **in die App eingebaut**:

- `tools/build.py` verkleinert die Bilder passend zum runden Display.
- Für jede Zoomstufe zerlegt es das Bild in Kacheln.
- Danach kompiliert es die App mit dem Garmin-Compiler `monkeyc`.

Die Uhr lädt immer nur die sichtbaren Kacheln. So bleibt der Speicherbedarf klein.

| Datei | Aufgabe |
|---|---|
| `tools/uploader.py`, `tools/uploader.html`, `FOTO_UPLOADER.bat` | Foto-Uploader (lokaler Webserver nur auf `127.0.0.1`) |
| `tools/i18n.py` | Texte auf Englisch, Deutsch, Spanisch und Französisch |
| `tools/build.py` | Bildverarbeitung, Zoomkacheln, Kompilieren |
| `tools/install_app.ps1` | Uhr erkennen und App per USB (MTP) nach `GARMIN\Apps` kopieren |
| `source/*.mc` | die App auf der Uhr (Monkey C) |
| `einstellungen.ini` | Einstellungen |
| `samples/` | Beispielbilder |
| `tests/` | automatische Tests (laufen auf GitHub vor jedem Build) |
| `packaging/`, `.github/workflows/windows.yml` | baut das Windows-Programm und das Installationsprogramm (GitHub Actions) |

Neue Version veröffentlichen: in `packaging/VERSION` eine höhere Nummer eintragen und hochladen. GitHub baut dann automatisch ein neues Release.

## Hilfe

- **Fragen und Hilfe:** [Discussions](https://github.com/4inzOoalGown/fenix-x7-pictures/discussions) – gerne auf Deutsch.
- **Etwas funktioniert nicht:** [Fehler melden](https://github.com/4inzOoalGown/fenix-x7-pictures/issues/new/choose). Bitte den Text aus „Details anzeigen“ im Foto-Uploader mitschicken.
- Den Developer Key bitte niemals posten.

## Datenschutz

Deine Fotos bleiben auf deinem PC und deiner Uhr. Der Foto-Uploader ist nur auf dem eigenen PC erreichbar und
sendet nichts ins Internet. Nur die einmalige Installation der Python-Pakete per `pip` (Entwickler-Variante) geht ins Internet.

Die Ordner `photos/`, `resources/photos/`, `vorschau/`, `bin/` und `developer_key/` sind per `.gitignore` vom Repository
ausgeschlossen. **Den Developer Key niemals hochladen oder weitergeben.**

## Beispielbilder

Die Landschaften in `samples/` sind per Programm erzeugt, es sind keine Fotos. Sie stehen wie der Code unter der MIT-Lizenz.

## Haftungsausschluss

Die Nutzung erfolgt auf eigene Gefahr. Der Foto-Uploader und die App für die Uhr sind ein kostenloses Hobbyprojekt ohne jede Gewährleistung. Für Schäden an Uhr, PC oder Daten wird keine Haftung übernommen, soweit das gesetzlich zulässig ist. Das ist kein offizielles Garmin-Produkt, und Garmin bietet dafür keinen Support.

## Lizenz

[MIT](LICENSE). Du darfst das Programm frei verwenden, ändern und weitergeben, es gibt aber keine Gewährleistung.

Das Windows-Programm enthält Python und die Java-Laufzeit Eclipse Temurin (GPLv2 mit Classpath Exception, Lizenztexte im Ordner `jre\legal`).

Garmin, Fenix und Connect IQ sind Marken von Garmin Ltd. bzw. ihrer Tochtergesellschaften. Dieses Projekt ist
ein privates Hobbyprojekt und steht in keiner Verbindung zu Garmin. Das Connect IQ SDK ist nicht enthalten und
unterliegt der Lizenz von Garmin.
