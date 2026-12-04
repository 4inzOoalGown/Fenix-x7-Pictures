[English](manual.md) · **Deutsch**

# Handbuch

Alle Einstellungen, Fehlerbehebung und technische Details. Installation und normale Benutzung stehen in der [README](../README.de.md).

## Einstellungen (`einstellungen.ini`)

Die wichtigen Einstellungen ändert der Foto-Uploader für dich. Die Datei lässt sich auch mit jedem Texteditor bearbeiten; danach die App neu erstellen.

### Galerie

| Einstellung | Werte | Bedeutung |
|---|---|---|
| `sprache` | `en`, `de`, `es`, `fr`, leer | Sprache des Programms und der Texte auf der Uhr. Leer = Sprache von Windows. |
| `geraet` | `fenix7x`, `fenix7` | Uhrmodell. |
| `zoom` | `ja`, `nein` | Zoom auf der Uhr. |
| `zoom_stufen` | z. B. `1.5, 2, 3, 4` | Zoomstufen zusätzlich zu 1×, höchstens 6, höchstens 6×. |
| `anpassung` | `kreis`, `mittel`, `voll` | Anpassung ans runde Display: ganzes Bild sichtbar / größer, Ecken leicht abgeschnitten / maximal groß. |
| `max_bilder` | 1–99 | Höchstzahl Bilder. |
| `hochskalieren` | `ja`, `nein` | Kleine Bilder vergrößern, damit sie das Display füllen. |
| `dithering` | `ja`, `nein` | Weichere Farbverläufe auf dem 64-Farben-Display. `ja` für Fotos, `nein` für Grafiken mit Text. |
| `farbsaettigung` | z. B. `1.2` | Farbsättigung (1,0 = unverändert). MIP-Displays wirken blass, 1,1–1,3 sieht meist besser aus. |
| `kontrast` | z. B. `1.05` | Kontrast (1,0 = unverändert). |
| `schaerfen` | `ja`, `nein` | Nach dem Verkleinern leicht nachschärfen. |
| `diashow_sekunden` | 2–600 | Sekunden pro Bild in der Diashow der Galerie. |
| `info_beim_start` | `ja`, `nein` | Bildname und Nummer beim Start anzeigen. |
| `touch_ausblenden_sekunden` | 0–60 | Zoom-Schaltflächen nach so vielen Sekunden ausblenden (0 = nur durch Antippen). |
| `max_app_kb` | z. B. `24576` | Selbst gewählter Sicherheitswert für die App-Größe in KB, kein offizieller Garmin-Grenzwert. |
| `sdk_pfad` | Pfad | Nur, wenn das SDK nicht automatisch gefunden wird. |
| `developer_key_pfad` | Pfad | Nur für einen bereits vorhandenen Developer Key. |

### Zifferblatt

| Einstellung | Werte | Bedeutung |
|---|---|---|
| `zifferblatt` | `ja`, `nein` | Auch das Zifferblatt „Photo Face“ erstellen. |
| `zb_farbe` | `farbe`, `grau`, `sw` | Farbe, Graustufen (4 Grautöne) oder kontrastreiches Schwarz-Weiß. |
| `zb_modus` | `fest`, `diashow` | Festes Bild oder Diashow. |
| `zb_intervall` | 1–1440 | Minuten bis zum nächsten Bild (Diashow). |
| `zb_felder` | z. B. `zeit, datum, akku` | Angezeigte Felder in dieser Reihenfolge: `zeit`, `datum`, `akku`, `schritte`, `puls`, `text`. |
| `zb_text` | bis 30 Zeichen | Eigener Text. Nicht erlaubt: `;` `#` `"` |
| `zb_position` | `oben`, `mitte`, `unten` | Position der Felder. |

Bilder fürs Zifferblatt werden in der Bilderliste mit ⌚ markiert (höchstens 10). Ohne Markierung wird Bild 1 verwendet.

## Dateien und Ordner

| Pfad | Inhalt |
|---|---|
| `photos/` | Deine Bilder für die Uhr (Kopien). `.zuschnitt.json` enthält die Zuschnitte, `.zifferblatt.json` die Auswahl fürs Zifferblatt. |
| `archive/` | Aus der Liste entfernte Bilder mit ihren Zuschnitten. |
| `ConnectIQ/` | Kopie des Garmin SDK für die portable Version (nur falls angelegt). |
| `developer_key/` | Signaturschlüssel der Apps. Aufbewahren, nie weitergeben. Geht er verloren, wird ein neuer erzeugt und die Apps müssen einmal neu installiert werden. |
| `bin/` | Fertige Apps `PhotoGallery.prg` und `PhotoFace.prg`. |
| `backup/` | Vorherige Versionen von der Uhr. |
| `vorschau/` | Vorschaubilder des letzten Erstellens. |

## Speicher und App-Größe

- Auf der Uhr ist immer nur ein Bild bzw. die sichtbaren Zoomkacheln geladen (4 Kacheln, beim Ziehen bis zu 9).
- Zoomkacheln brauchen Platz: 15 Fotos mit 1,5×/2×/3×/4× ergeben ca. 8–10 MB. Installiert oder startet die Uhr die App nicht, die App verkleinern: zuerst `zoom_stufen = 1.5, 2, 3` (spart etwa die Hälfte), dann weniger Bilder, dann `zoom = nein`.
- Für scharfen 4×-Zoom sollte ein Bild (bzw. sein Ausschnitt) mindestens ca. 1200 Pixel breit sein.
- Schwarz-Weiß-Zifferblätter brauchen deutlich weniger Speicher als farbige.

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| Windows meldet „Der Computer wurde durch Windows geschützt“ | **Weitere Informationen → Trotzdem ausführen** klicken. Das Programm ist nicht kostenpflichtig signiert. |
| „Garmin Connect IQ SDK fehlt“ | Dem Einrichtungs-Assistenten im Programm folgen: SDK Manager → anmelden → SDK herunterladen → „Use as Current SDK“. |
| „Uhrmodell … fehlt im SDK“ | SDK Manager → Devices → Modell suchen (z. B. *fenix 7X*) und herunterladen. |
| „Kompilieren fehlgeschlagen“ | SDK im SDK Manager aktualisieren. Die genaue Meldung steht unter **Details anzeigen**. |
| Problem mit dem Developer Key | Ordner `developer_key` umbenennen und neu erstellen. Danach die Apps einmal neu installieren. |
| Die App wäre zu groß | Siehe *Speicher und App-Größe*. |
| Die Uhr wird nicht gefunden | Original-Garmin-Kabel verwenden (manche Kabel laden nur), Garmin Express schließen, Uhr neu anstecken. |
| Kopieren auf die Uhr schlägt fehl | Freien Speicher auf der Uhr und das Kabel prüfen. Von Hand: `bin\PhotoGallery.prg` (und `bin\PhotoFace.prg`) im Datei-Explorer → Uhr → Interner Speicher → `GARMIN\Apps` kopieren. |
| Die App erscheint nicht auf der Uhr | Nach dem Trennen ein paar Sekunden warten. START drücken, die App steht evtl. ganz unten unter „Hinzufügen“. |
| Touch reagiert nicht | Touchscreen in den Einstellungen der Uhr einschalten. Die Tasten funktionieren immer. |
| Das Zifferblatt wird nicht angezeigt | UP gedrückt halten → Zifferblatt → „Photo Face“ wählen. |
| Ein Bild wird übersprungen | Es ist beschädigt oder zu groß: im Bildprogramm öffnen und neu als JPG speichern. |

Absturzdetails: Die Uhr kann einen Bericht in `GARMIN\Apps\LOGS` schreiben (Ordner `LOGS` anlegen, falls er fehlt).

## Wie der Zoom funktioniert

Ein Bild in Displaygröße enthält nicht mehr Details. Deshalb werden die Zoomstufen am PC aus dem Originalfoto berechnet und in Kacheln mit halber Displaygröße zerlegt. Die Uhr lädt nur die Kacheln, die sie gerade braucht (`WatchUi.loadResource` und `Dc.drawBitmap`, kein Skalieren auf der Uhr). Vor jedem Erstellen werden tausende Ausschnitte pixelgenau mit dem Original verglichen.

## Simulator

`TEST_SIMULATOR.bat` (Entwickler-Variante) startet den Garmin-Simulator mit der fertigen Galerie. Tasten werden mit der Maus angeklickt, Ziehen mit gedrückter Maustaste simuliert Touch. Speicher: Simulator-Menü *File → View Memory*.
