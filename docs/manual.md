**English** · [Deutsch](manual.de.md)

# Manual

Reference for all settings, troubleshooting and technical details. For installation and everyday use see the [README](../README.md).

## Settings (`einstellungen.ini`)

The Foto-Uploader changes the important settings for you. The file can also be edited with any text editor; after a change, build the app again. The setting names are German for compatibility with older versions.

### Gallery

| Setting | Values | Meaning |
|---|---|---|
| `sprache` | `en`, `de`, `es`, `fr`, empty | Language of the program and the texts on the watch. Empty = language of Windows. |
| `geraet` | `fenix7x`, `fenix7` | Watch model. |
| `zoom` | `ja`, `nein` | Zoom on the watch. |
| `zoom_stufen` | e.g. `1.5, 2, 3, 4` | Zoom levels in addition to 1×, at most 6, at most 6×. |
| `anpassung` | `kreis`, `mittel`, `voll` | Fit on the round display: whole picture visible / larger, corners slightly cut / as large as possible. |
| `max_bilder` | 1–99 | Maximum number of pictures. |
| `hochskalieren` | `ja`, `nein` | Enlarge small pictures to fill the display. |
| `dithering` | `ja`, `nein` | Smoother gradients on the 64-color display. `ja` for photos, `nein` for graphics with text. |
| `farbsaettigung` | e.g. `1.2` | Color saturation (1.0 = unchanged). MIP displays look pale, 1.1–1.3 usually looks better. |
| `kontrast` | e.g. `1.05` | Contrast (1.0 = unchanged). |
| `schaerfen` | `ja`, `nein` | Sharpen slightly after scaling. |
| `diashow_sekunden` | 2–600 | Seconds per picture in the slideshow of the gallery app. |
| `info_beim_start` | `ja`, `nein` | Show picture name and number when the app starts. |
| `touch_ausblenden_sekunden` | 0–60 | Hide the zoom buttons after this many seconds (0 = only by tapping). |
| `max_app_kb` | e.g. `24576` | Self-chosen safety limit for the app size in KB. Not an official Garmin limit. |
| `sdk_pfad` | path | Only if the SDK is not found automatically. |
| `developer_key_pfad` | path | Only to use an existing developer key. |

### Watch face

| Setting | Values | Meaning |
|---|---|---|
| `zifferblatt` | `ja`, `nein` | Also build the watch face “Photo Face”. |
| `zb_farbe` | `farbe`, `grau`, `sw` | Color, grayscale (4 gray levels) or high-contrast black & white. |
| `zb_modus` | `fest`, `diashow` | Fixed picture or slideshow. |
| `zb_intervall` | 1–1440 | Minutes until the next picture (slideshow). |
| `zb_felder` | e.g. `zeit, datum, akku` | Shown fields in this order: `zeit` (time), `datum` (date), `akku` (battery), `schritte` (steps), `puls` (heart rate), `text`. |
| `zb_text` | up to 30 characters | Own text. Not allowed: `;` `#` `"` |
| `zb_position` | `oben`, `mitte`, `unten` | Position of the fields (top, middle, bottom). |

Pictures for the watch face are marked with ⌚ in the picture list (at most 10). Without a mark, picture 1 is used.

## Files and folders

| Path | Content |
|---|---|
| `photos/` | Your pictures for the watch (copies). `.zuschnitt.json` holds the crops, `.zifferblatt.json` the watch face selection. |
| `archive/` | Pictures removed from the list, with their crops. |
| `ConnectIQ/` | Copy of the Garmin SDK for the portable version (only if created). |
| `developer_key/` | Signing key of the apps. Keep it, never share it. If it is lost, a new one is created and the apps must be installed once more. |
| `bin/` | Built apps `PhotoGallery.prg` and `PhotoFace.prg`. |
| `backup/` | Previous app versions from the watch. |
| `vorschau/` | Preview pictures of the last build. |

## Memory and app size

- On the watch only one picture or the visible zoom tiles are loaded (4 tiles, up to 9 while dragging).
- Zoom tiles need space: 15 photos with 1.5×/2×/3×/4× give about 8–10 MB. If the watch does not install or start the app, make it smaller: first `zoom_stufen = 1.5, 2, 3` (about half the size), then fewer pictures, then `zoom = nein`.
- For a sharp 4× zoom a picture (or its crop) should be at least about 1200 pixels wide.
- Black & white watch faces need much less memory than color ones.

## Troubleshooting

| Problem | Solution |
|---|---|
| Windows says “Windows protected your PC” | Click **More info → Run anyway**. The program is not signed with a paid certificate. |
| “Garmin Connect IQ SDK missing” | Follow the setup assistant in the program: SDK Manager → sign in → download the SDK → “Use as Current SDK”. |
| “Watch model … missing in the SDK” | SDK Manager → Devices → search for your model (e.g. *fenix 7X*) and download it. |
| “Compiling failed” | Update the SDK in the SDK Manager. The exact message is under **Show details**. |
| Problem with the developer key | Rename the folder `developer_key` and build again. Then install the apps once more. |
| The app would be too large | See *Memory and app size*. |
| The watch is not found | Use the original Garmin cable (some cables only charge), close Garmin Express, reconnect the watch. |
| Copying to the watch fails | Check the free space on the watch and the cable. Manual way: copy `bin\PhotoGallery.prg` (and `bin\PhotoFace.prg`) via File Explorer → watch → Internal Storage → `GARMIN\Apps`. |
| The app does not appear on the watch | Wait a few seconds after unplugging. Press START, the app may be at the bottom under “Add”. |
| Touch does not react | Switch the touchscreen on in the watch settings. The buttons always work. |
| The watch face is not shown | Hold UP → Watch face → choose “Photo Face”. |
| A picture is skipped | It is damaged or too large: open it in an image program and save it again as JPG. |

Crash details: the watch can write a report to `GARMIN\Apps\LOGS` (create the folder `LOGS` if it is missing).

## How the zoom works

A picture the size of the display does not contain more details, so the zoom levels are calculated on the PC from the original photo and cut into tiles of half the display size. The watch only loads the tiles it needs (`WatchUi.loadResource` and `Dc.drawBitmap`, no scaling on the watch). Before every build, thousands of views are compared pixel by pixel with the original.

## Simulator

`TEST_SIMULATOR.bat` (developer version) starts the Garmin simulator with the built gallery. Buttons are clicked with the mouse; dragging with the mouse simulates touch. Memory: simulator menu *File → View Memory*.
