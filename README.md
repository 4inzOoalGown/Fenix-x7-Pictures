**English** · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md)

# Fenix 7 / 7X Pictures – photo gallery for Garmin watches

> **Status (December 4, 2026, version 1.5.0):** This project is finished and is no longer actively developed. The current version works and stays available. Questions in the Discussions are welcome, but answers or fixes cannot be promised.

View your own photos **offline** on a Garmin Fenix 7 / 7X, with zoom up to 4× and panning
with the buttons or the touchscreen. No smartphone, no Wi-Fi and no account on the watch needed.

The pictures get onto the watch with the **Foto-Uploader**:
1. Connect the watch via USB.
2. Drag pictures into the window and crop them if you like.
3. Click “Send to watch”.

![Foto-Uploader: pictures as the watch shows them](docs/screenshot.png)

![Cropping with a live preview of the watch](docs/crop.png)

## Download and installation (Windows)

1. Under **[Releases](https://github.com/4inzOoalGown/fenix-x7-pictures/releases/latest)**, download **`Foto-Uploader-Setup.exe`** and open it.
2. If Windows says “Windows protected your PC”: click **More info** and then **Run anyway**. The message appears because the program is not signed with a paid certificate.
3. Install it. No administrator rights are needed, Python and Java are already included.
4. Start **Foto-Uploader** from the desktop shortcut. The first time, an assistant guides you through the one-time setup of Garmin's free Connect IQ SDK. It takes about 10 minutes and needs a Garmin account. Garmin does not allow the SDK to be included.

Then: connect the watch via USB, drag pictures in, click **Send to watch**.

The program and the texts on the watch are available in **English, German, Spanish and French**. The language follows Windows and can be changed at the top right.

## Portable version (USB stick)

1. Download **`Foto-Uploader-portable.zip`** from the [Releases](https://github.com/4inzOoalGown/fenix-x7-pictures/releases/latest) and unzip it onto a USB stick.
2. Start **`Foto-Uploader.exe`** from the stick. Pictures, the archive, settings and the developer key are stored on the stick.
3. To use it on PCs without the Garmin setup: on a PC where the Garmin SDK is set up, open **Settings → Portable version** and click **Copy Garmin SDK into the program folder** (once, about 300–700 MB). After that the stick works on any Windows PC.

Only copy the Garmin SDK for your own use – do not share a stick or folder containing it.

## Features

- **Foto-Uploader** (Windows, own window):
  - Add, sort and remove pictures by drag & drop. JPG, PNG, WEBP and HEIC are supported.
  - **Watch view:** every picture is shown as it looks on the round display with its 64 colors.
  - **Cropping** with a live preview of the watch. The yellow circle shows what is visible on the watch. The original stays unchanged.
  - Seven sample pictures to try it out, loaded with one click.
  - **Archive:** pictures you remove go to an archive (with their crop) – restore them or delete them for good.
  - Detects automatically whether the watch is connected via USB and warns about a wrong model.
  - One click processes the pictures, builds the app and copies it to the watch.
  - If the watch is not connected yet, the program waits until it is detected.
  - If pictures and settings have not changed, nothing is rebuilt and the app is copied right away.
  - The previous version is saved automatically in `backup\`.
- **Watch face “Photo Face”:** your picture as a watch face with time, date, battery, steps, heart rate or your own text – each can be switched on and off and sorted on the PC. Color, grayscale or high-contrast black & white, fixed picture or slideshow with a chosen interval.
- **App on the watch:**
  - Browse pictures with UP/DOWN or by swiping.
  - Zoom 1× to 4×: the zoom levels are calculated from the original photos and are therefore sharp.
  - **Double tap** zooms into the tapped spot. There are also +/− buttons on the display and START/UP/DOWN.
  - Move the visible part with the buttons, by swiping or by dragging with a finger.
  - Slideshow and picture info.
  - Picture processing for the 64-color MIP display: saturation, contrast, sharpening, dithering.

## Supported watches

| Model | Setting |
|---|---|
| Fenix 7X, 7X Solar, 7X Sapphire Solar | `fenix7x` (default) |
| Fenix 7, 7 Solar, 7 Sapphire Solar | `fenix7` |

Not supported: Fenix 7S and the Pro models, which have their own device profiles.

## Controls on the watch

| | Buttons | Touchscreen |
|---|---|---|
| Next / previous picture | DOWN / UP | swipe left / right |
| Zoom in | START, then UP | double tap (zooms into the spot) or (+) |
| Zoom out | DOWN (below 1.5× back to the normal view) | (−), or double tap at the highest level |
| Move the visible part | START switches to Up/Down or Left/Right | drag or swipe with a finger |
| Back to the normal view | BACK | |
| Picture info, slideshow | hold UP | |

Two-finger zoom is not possible because Garmin watches do not pass multi-finger gestures to apps.

## Without the installer (for developers, about 20 minutes once)

1. Install **Python 3** from [python.org](https://www.python.org/downloads/) and tick **“Add python.exe to PATH”**.
2. Install **Java**, e.g. [Eclipse Temurin](https://adoptium.net/), and tick “Add to PATH” and “Set JAVA_HOME”.
3. Set up the **Garmin Connect IQ SDK**: install the [SDK Manager](https://developer.garmin.com/connect-iq/sdk/), then download the latest SDK and, under “Devices”, your watch model (e.g. *fenix 7X*).
4. Download this project: green button **Code → Download ZIP**, then unzip it.
5. Double-click **`FOTO_UPLOADER.bat`**. The interface opens in the browser; keep the black window open.

The program installs the packages Pillow and cryptography and creates the signing key (developer key) by itself on first start.
`BUILD_APP.bat`, `INSTALL_APP.bat` and `TEST_SIMULATOR.bat` still work without the interface.
The first build with zoom takes a few minutes; with “up to 2×” or “no zoom” it is much faster.
All settings, troubleshooting and technical details: [manual](docs/manual.md).

## How it works

Connect IQ apps cannot read arbitrary picture files from the watch storage. That is why the photos are
**built into the app** as resources:

- `tools/build.py` scales the pictures to fit the round display.
- For every zoom level it cuts the picture into tiles.
- Then it compiles the app with the Garmin compiler `monkeyc`.

The watch only loads the visible tiles, so it needs little memory.

| File | Purpose |
|---|---|
| `tools/uploader.py`, `tools/uploader.html`, `FOTO_UPLOADER.bat` | Foto-Uploader (local web server on `127.0.0.1` only) |
| `tools/i18n.py` | texts in English, German, Spanish and French |
| `tools/build.py` | image processing, zoom tiles, compiling |
| `tools/install_app.ps1` | detect the watch and copy the app via USB (MTP) to `GARMIN\Apps` |
| `source/*.mc` | the app on the watch (Monkey C) |
| `einstellungen.ini` | settings (the setting names are German for compatibility) |
| `samples/` | sample pictures |
| `tests/` | automatic tests (run on GitHub before every build) |
| `packaging/`, `.github/workflows/windows.yml` | build the Windows program and the installer (GitHub Actions) |

New releases: raise the version in `packaging/VERSION` and push it. GitHub then builds and publishes a new release.

## Help

- **Questions and help:** [Discussions](https://github.com/4inzOoalGown/fenix-x7-pictures/discussions) – English, Deutsch, Español and Français are welcome.
- **Something does not work:** [open an issue](https://github.com/4inzOoalGown/fenix-x7-pictures/issues/new/choose). Please add the text from “Show details” in the Foto-Uploader.
- Please never post your developer key.

## Privacy

Your photos stay on your PC and your watch. The Foto-Uploader can only be reached from your own PC and
sends nothing to the internet. Only the one-time installation of Python packages via `pip` (developer version) goes online.

The folders `photos/`, `resources/photos/`, `vorschau/`, `bin/` and `developer_key/` are excluded from the repository via
`.gitignore`. **Never upload or share the developer key.**

## Sample pictures

The landscapes in `samples/` are generated by a program, they are not photos. Like the code, they are under the MIT license.

## Disclaimer

Use at your own risk. The Foto-Uploader and the watch app are a free hobby project without any warranty. No liability is accepted for damage to the watch, PC or data, as far as permitted by law. This is not an official Garmin product, and Garmin provides no support for it.

## License

[MIT](LICENSE). You may use, change and share the program freely, but there is no warranty.

The Windows program includes Python and the Java runtime Eclipse Temurin (GPLv2 with Classpath Exception, license texts in the folder `jre\legal`).

Garmin, Fenix and Connect IQ are trademarks of Garmin Ltd. or its subsidiaries. This is a private hobby project
and is not affiliated with Garmin. The Connect IQ SDK is not included and is subject to Garmin's license.
