#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photo Gallery fuer Garmin Fenix 7X / 7 - Bildverarbeitung, Zoomkacheln und Build.

Wird normalerweise von BUILD_APP.bat gestartet. Ablauf:
  1. Einstellungen lesen
  2. Python-Pakete pruefen (Pillow)
  3. Bilder aus photos/ lesen, sortieren, pruefen
  4. Connect IQ SDK und Geraeteprofil suchen, Grenzwerte auslesen
  5. Bilder fuer das 64-Farben-Display optimieren, Zoomkacheln erzeugen,
     Ressourcen ablegen und den Zoom pixelgenau selbst testen
  6. Developer Key pruefen bzw. erzeugen
  7. App kompilieren (monkeyc)
  8. Groesse pruefen, ggf. Bilder verkleinern und erneut kompilieren

Optionen:
  --nur-bilder   Nur Bilder verarbeiten (ohne SDK, ohne Kompilieren)
"""

import sys

if sys.version_info < (3, 8):
    print("FEHLER: Python 3.8 oder neuer wird benoetigt. Installiert ist "
          + sys.version.split()[0] + ".")
    print("Bitte die aktuelle Version von https://www.python.org/downloads/ installieren.")
    sys.exit(1)

import argparse
import configparser
import importlib
import json
import math
import os
import re
import shutil
import site
import subprocess
from pathlib import Path

try:  # Umlaute auch bei umgeleiteter Ausgabe nicht abstuerzen lassen
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
except Exception:
    pass

# ---------------------------------------------------------------------------
# Feste Werte
# ---------------------------------------------------------------------------
PROJECT = Path(__file__).resolve().parent.parent
PHOTOS_DIR = PROJECT / "photos"
RES_PHOTOS_DIR = PROJECT / "resources" / "photos"
ICON_FILE = PROJECT / "resources" / "drawables" / "launcher_icon.png"
ICON_MASTER = PROJECT / "tools" / "icon_master.png"
PHOTO_DATA_MC = PROJECT / "source" / "PhotoData.mc"
JUNGLE = PROJECT / "monkey.jungle"
BIN_DIR = PROJECT / "bin"
PRG_FILE = BIN_DIR / "PhotoGallery.prg"
KEY_DIR = PROJECT / "developer_key"
DEFAULT_KEY = KEY_DIR / "developer_key.der"
PREVIEW_DIR = PROJECT / "vorschau"
SETTINGS_FILE = PROJECT / "einstellungen.ini"

MANIFEST = PROJECT / "manifest.xml"

# Unterstuetzte Geraete (Einstellung 'geraet'). Die Bildschirmgroesse wird
# moeglichst aus dem installierten SDK gelesen; die Werte hier sind nur
# Rueckfallwerte, falls das Geraeteprofil nicht lesbar ist.
DEVICES = {
    "fenix7x": {"name": "Fenix 7X", "screen": (280, 280), "match": r"f.nix\s*7\s*x"},
    "fenix7": {"name": "Fenix 7", "screen": (260, 260), "match": r"f.nix\s*7"},
}
FALLBACK_ICON = (40, 40)
DEVICE_ID = "fenix7x"      # wird in main() aus den Einstellungen gesetzt
DEVICE_NAME = "Fenix 7X"
SUPPORTED_EXT = (".png", ".jpg", ".jpeg")
MAX_SOURCE_PIXELS = 250_000_000  # Schutz gegen riesige/defekte Dateien
MAX_NAME_LEN = 18
MIN_SCALE_FACTOR = 0.5
MAX_SHRINK_ROUNDS = 3


class BuildError(Exception):
    """Fehler mit verstaendlicher deutscher Meldung."""


# ---------------------------------------------------------------------------
# Ausgabe
# ---------------------------------------------------------------------------
def say(text=""):
    print(text, flush=True)


def headline(text):
    say()
    say("=" * 64)
    say("  " + text)
    say("=" * 64)


def step(num, total, text):
    say()
    say("[{}/{}] {}".format(num, total, text))


def warn(text):
    for i, line in enumerate(text.splitlines()):
        say(("  WARNUNG: " if i == 0 else "           ") + line)


def info(text):
    for line in text.splitlines():
        say("  " + line)


# ---------------------------------------------------------------------------
# Einstellungen
# ---------------------------------------------------------------------------
DEFAULTS = {
    "geraet": "fenix7x",
    "zoom": "ja",
    "zoom_stufen": "1.5, 2, 3, 4",
    "anpassung": "kreis",
    "max_bilder": "15",
    "hochskalieren": "ja",
    "dithering": "ja",
    "farbsaettigung": "1.2",
    "kontrast": "1.05",
    "schaerfen": "ja",
    "diashow_sekunden": "5",
    "info_beim_start": "nein",
    "touch_ausblenden_sekunden": "3",
    "max_app_kb": "24576",
    "sdk_pfad": "",
    "developer_key_pfad": "",
}


def _bool(value, key):
    v = value.strip().lower()
    if v in ("ja", "j", "yes", "y", "true", "1", "an", "ein"):
        return True
    if v in ("nein", "n", "no", "false", "0", "aus"):
        return False
    raise BuildError("Einstellung '{}' in einstellungen.ini muss 'ja' oder 'nein' sein "
                     "(gefunden: '{}').".format(key, value))


def _number(value, key, lo, hi, cast=float):
    try:
        n = cast(value.strip().replace(",", "."))
    except ValueError:
        raise BuildError("Einstellung '{}' in einstellungen.ini ist keine gueltige Zahl "
                         "(gefunden: '{}').".format(key, value))
    if not (lo <= n <= hi):
        raise BuildError("Einstellung '{}' muss zwischen {} und {} liegen (gefunden: {})."
                         .format(key, lo, hi, n))
    return n


def load_settings():
    raw = dict(DEFAULTS)
    if SETTINGS_FILE.exists():
        cp = configparser.ConfigParser(inline_comment_prefixes=(";", "#"))
        try:
            cp.read(str(SETTINGS_FILE), encoding="utf-8-sig")
        except (configparser.Error, UnicodeDecodeError) as e:
            raise BuildError("einstellungen.ini ist fehlerhaft und kann nicht gelesen werden:\n"
                             + str(e))
        if cp.has_section("galerie"):
            for k, v in cp.items("galerie"):
                if k in raw:
                    raw[k] = v
                else:
                    warn("Unbekannte Einstellung '{}' in einstellungen.ini wird ignoriert.".format(k))
    else:
        warn("einstellungen.ini fehlt - es werden Standardwerte verwendet.")

    mode = raw["anpassung"].strip().lower()
    if mode not in ("kreis", "mittel", "voll"):
        raise BuildError("Einstellung 'anpassung' muss 'kreis', 'mittel' oder 'voll' sein "
                         "(gefunden: '{}').".format(raw["anpassung"]))
    device = raw["geraet"].strip().lower().replace(" ", "").replace("-", "")
    if device not in DEVICES:
        raise BuildError("Einstellung 'geraet' muss 'fenix7x' oder 'fenix7' sein "
                         "(gefunden: '{}').".format(raw["geraet"]))
    zoom = _bool(raw["zoom"], "zoom")
    levels = []
    if zoom:
        text = raw["zoom_stufen"].strip()
        # "1.5, 2, 3, 4" (Punkt als Dezimalzeichen) oder "1,5; 2; 3; 4"
        parts = text.split(";") if ";" in text else re.split(r",\s*|\s+", text)
        for part in parts:
            part = part.strip().lower().rstrip("x").strip()
            if not part:
                continue
            z = _number(part, "zoom_stufen (Beispiel: 1.5, 2, 3, 4)", 1.1, 6.0)
            if z not in levels:
                levels.append(z)
        levels.sort()
        if not levels:
            raise BuildError("Einstellung 'zoom_stufen' enthaelt keine gueltige Zoomstufe "
                             "(Beispiel: zoom_stufen = 1.5, 2, 3, 4).")
        if len(levels) > 6:
            raise BuildError("Hoechstens 6 Zoomstufen sind moeglich (Einstellung 'zoom_stufen').")
    return {
        "geraet": device,
        "zoom_stufen": levels,
        "anpassung": mode,
        "max_bilder": int(_number(raw["max_bilder"], "max_bilder", 1, 99, int)),
        "hochskalieren": _bool(raw["hochskalieren"], "hochskalieren"),
        "dithering": _bool(raw["dithering"], "dithering"),
        "farbsaettigung": _number(raw["farbsaettigung"], "farbsaettigung", 0.0, 3.0),
        "kontrast": _number(raw["kontrast"], "kontrast", 0.5, 2.0),
        "schaerfen": _bool(raw["schaerfen"], "schaerfen"),
        "diashow_sekunden": _number(raw["diashow_sekunden"], "diashow_sekunden", 2, 600),
        "info_beim_start": _bool(raw["info_beim_start"], "info_beim_start"),
        "touch_ausblenden_sekunden": _number(raw["touch_ausblenden_sekunden"],
                                             "touch_ausblenden_sekunden", 0, 60),
        "max_app_kb": int(_number(raw["max_app_kb"], "max_app_kb", 100, 100000, int)),
        "sdk_pfad": raw["sdk_pfad"].strip().strip('"'),
        "developer_key_pfad": raw["developer_key_pfad"].strip().strip('"'),
    }


# ---------------------------------------------------------------------------
# Python-Pakete
# ---------------------------------------------------------------------------
def ensure_package(module, pip_name):
    try:
        return importlib.import_module(module)
    except ImportError:
        pass
    say("  {} ist noch nicht installiert. Installation laeuft (einmalig, Internet noetig) ..."
        .format(pip_name))
    cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", pip_name]
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    if not in_venv:
        cmd.insert(4, "--user")
    try:
        result = subprocess.run(cmd)
        ok = result.returncode == 0
    except OSError:
        ok = False
    if ok:
        # Benutzer-Paketordner kann erst jetzt entstanden sein.
        try:
            user_site = site.getusersitepackages()
            if os.path.isdir(user_site) and user_site not in sys.path:
                sys.path.append(user_site)
        except Exception:
            pass
        importlib.invalidate_caches()
        try:
            return importlib.import_module(module)
        except ImportError:
            pass
    raise BuildError(
        "Das Python-Paket '{0}' konnte nicht installiert werden.\n"
        "Moegliche Ursachen: keine Internetverbindung oder pip fehlt.\n"
        "Loesung: Eingabeaufforderung oeffnen und eingeben:\n"
        "    py -m pip install {0}\n"
        "Danach BUILD_APP.bat erneut starten.".format(pip_name))


# ---------------------------------------------------------------------------
# Bilder suchen
# ---------------------------------------------------------------------------
def natural_key(name):
    parts = re.split(r"(\d+)", name.lower())
    return [int(p) if p.isdigit() else p for p in parts]


def find_photos(max_count):
    if not PHOTOS_DIR.is_dir():
        PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
        raise BuildError("Der Ordner 'photos' fehlte und wurde gerade angelegt.\n"
                         "Bitte PNG-Bilder hineinkopieren und BUILD_APP.bat erneut starten.\n"
                         "Ordner: {}".format(PHOTOS_DIR))
    files, ignored = [], []
    for p in PHOTOS_DIR.iterdir():
        if not p.is_file() or p.name.startswith(".") or p.name.lower() == "desktop.ini":
            continue
        if p.name.lower() in ("thumbs.db", "lies_mich.txt"):
            continue
        if p.suffix.lower() in SUPPORTED_EXT:
            files.append(p)
        else:
            ignored.append(p.name)
    files.sort(key=lambda p: natural_key(p.name))
    if ignored:
        warn("Diese Dateien sind keine PNG/JPG-Bilder und werden ignoriert:\n  "
             + "\n  ".join(sorted(ignored)))
    if not files:
        raise BuildError("Im Ordner 'photos' wurde kein Bild gefunden.\n"
                         "Bitte 1 bis {} PNG-Bilder hineinkopieren (z. B. bild01.png) und\n"
                         "BUILD_APP.bat erneut starten.\nOrdner: {}".format(max_count, PHOTOS_DIR))
    skipped = []
    if len(files) > max_count:
        skipped = files[max_count:]
        files = files[:max_count]
        warn("Zu viele Bilder: {} gefunden, erlaubt sind {} (Einstellung max_bilder).\n"
             "Verwendet werden die ersten {} in alphabetischer Reihenfolge.\n"
             "Nicht verwendet: {}".format(len(files) + len(skipped), max_count, max_count,
                                          ", ".join(p.name for p in skipped)))
    return files


# ---------------------------------------------------------------------------
# SDK und Geraeteprofil
# ---------------------------------------------------------------------------
def ciq_homes():
    homes = []
    override = os.environ.get("PG_CIQ_HOME")
    if override:
        homes.append(Path(override))
    appdata = os.environ.get("APPDATA")
    if appdata:
        homes.append(Path(appdata) / "Garmin" / "ConnectIQ")
    home = Path.home()
    homes.append(home / ".Garmin" / "ConnectIQ")
    homes.append(home / "Library" / "Application Support" / "Garmin" / "ConnectIQ")
    return [h for h in homes if h.is_dir()]


def _monkeyc_in(sdk_dir):
    names = ["monkeyc.bat", "monkeyc"] if os.name == "nt" else ["monkeyc", "monkeyc.bat"]
    for n in names:
        p = Path(sdk_dir) / "bin" / n
        if p.is_file():
            return p
    return None


def _version_tuple(name):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", name)
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def find_monkeyc(settings):
    if settings["sdk_pfad"]:
        p = _monkeyc_in(settings["sdk_pfad"])
        if p:
            return p
        raise BuildError("Im eingestellten SDK-Pfad wurde kein Compiler (bin\\monkeyc.bat) gefunden:\n"
                         "  {}\nBitte 'sdk_pfad' in einstellungen.ini pruefen oder leer lassen."
                         .format(settings["sdk_pfad"]))
    for home in ciq_homes():
        cfg = home / "current-sdk.cfg"
        if cfg.is_file():
            try:
                sdk = cfg.read_text(encoding="utf-8", errors="replace").strip().strip('"')
                p = _monkeyc_in(sdk) if sdk else None
                if p:
                    return p
            except OSError:
                pass
        sdks = home / "Sdks"
        if sdks.is_dir():
            cands = sorted((d for d in sdks.iterdir() if d.is_dir()),
                           key=lambda d: _version_tuple(d.name), reverse=True)
            for d in cands:
                p = _monkeyc_in(d)
                if p:
                    return p
    for n in ("monkeyc.bat", "monkeyc"):
        w = shutil.which(n)
        if w:
            return Path(w)
    return None


SDK_HELP = """Das Garmin Connect IQ SDK wurde nicht gefunden.

Einmalige Installation (ca. 15 Minuten):
  1. Im Browser oeffnen:  https://developer.garmin.com/connect-iq/sdk/
  2. Den "SDK Manager" fuer Windows herunterladen und starten.
  3. Mit dem Garmin-Konto anmelden (dasselbe wie fuer Garmin Connect).
  4. Im Bereich "SDK": die neueste Version herunterladen und als
     aktuelles SDK verwenden ("Use as current SDK" o. ae.).
  5. Im Bereich "Devices": nach "fenix 7X" suchen und genau dieses
     Geraet herunterladen (bzw. das in einstellungen.ini gewaehlte Modell).
  6. Falls noch nicht vorhanden: Java installieren (siehe README_DE.txt).
  7. BUILD_APP.bat erneut starten.

Falls das SDK an einem ungewoehnlichen Ort liegt, den Pfad in
einstellungen.ini unter 'sdk_pfad' eintragen."""


def find_device_dir():
    for home in ciq_homes():
        d = home / "Devices" / DEVICE_ID
        if d.is_dir():
            return d
    return None


def _walk(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            for x in _walk(v):
                yield x
    elif isinstance(obj, list):
        for v in obj:
            for x in _walk(v):
                yield x


def _parse_color(v):
    if isinstance(v, int) and 0 <= v <= 0xFFFFFF:
        return v
    if isinstance(v, str):
        s = v.strip().lower().replace("#", "").replace("0x", "")
        if re.fullmatch(r"[0-9a-f]{6}", s):
            return int(s, 16)
    return None


def read_device_profile(device_dir):
    """Liest Bildschirmgroesse, Speichergrenze, Icon-Groesse und Farbpalette
    aus dem installierten Geraeteprofil. Unbekanntes bleibt None."""
    prof = {"screen": None, "memory": None, "icon": None, "palette": None, "files": []}
    if device_dir is None:
        return prof
    for fname in ("compiler.json", "simulator.json"):
        f = device_dir / fname
        if not f.is_file():
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8-sig", errors="replace"))
        except (OSError, ValueError):
            warn("{} im Geraeteprofil ist nicht lesbar.".format(fname))
            continue
        prof["files"].append(fname)
        for d in _walk(data):
            for key, val in d.items():
                lk = key.lower()
                if lk == "resolution" and isinstance(val, dict) and prof["screen"] is None:
                    w, h = val.get("width"), val.get("height")
                    if isinstance(w, int) and isinstance(h, int) and 50 < w < 2000 and 50 < h < 2000:
                        prof["screen"] = (w, h)
                elif lk == "launchericon" and isinstance(val, dict) and prof["icon"] is None:
                    w, h = val.get("width"), val.get("height")
                    if isinstance(w, int) and isinstance(h, int) and 8 <= w <= 512 and 8 <= h <= 512:
                        prof["icon"] = (w, h)
                elif lk == "palette" and prof["palette"] is None:
                    colors = val.get("colors") if isinstance(val, dict) else val
                    if isinstance(colors, list):
                        parsed = [_parse_color(c) for c in colors]
                        parsed = [c for c in parsed if c is not None]
                        if 2 <= len(parsed) <= 256:
                            prof["palette"] = sorted(set(parsed))
                elif lk == "apptypes" and isinstance(val, list) and prof["memory"] is None:
                    for at in val:
                        if not isinstance(at, dict):
                            continue
                        t = str(at.get("type", "")).lower().replace("-", "").replace("_", "")
                        mem = at.get("memoryLimit")
                        if t == "watchapp" and isinstance(mem, int) and mem > 0:
                            prof["memory"] = mem
    return prof


def default_palette():
    # 64 Farben = je 4 Stufen fuer Rot, Gruen, Blau (2 Bit pro Kanal).
    levels = (0x00, 0x55, 0xAA, 0xFF)
    return [(r << 16) | (g << 8) | b for r in levels for g in levels for b in levels]


# ---------------------------------------------------------------------------
# Bildverarbeitung
# ---------------------------------------------------------------------------
def target_size(w, h, screen, mode, upscale, factor):
    sw, sh = screen
    diameter = min(sw, sh)
    s_circle = diameter / math.hypot(w, h)          # ganzes Bild im Kreis
    s_box = min(sw / w, sh / h)                       # Bild fuellt das Quadrat
    if mode == "kreis":
        s = s_circle
    elif mode == "voll":
        s = s_box
    else:
        s = (s_circle + s_box) / 2.0
    if not upscale:
        s = min(s, 1.0)
    s *= factor
    tw = max(8, min(sw, int(w * s)))
    th = max(8, min(sh, int(h * s)))
    return tw, th


def safe_display_name(path):
    # Reihenfolge-Praefix des Foto-Uploaders ("03_Urlaub") nicht anzeigen
    name = re.sub(r"^\d{1,3}_(?=.)", "", path.stem)
    out = []
    for ch in name:
        if ch in '"\\':
            continue
        if 32 <= ord(ch) <= 126 or ch in "äöüÄÖÜéèàçâêôîûÉÈÀ":
            out.append(ch)
        else:
            out.append("_")
    s = "".join(out).strip() or "Bild"
    if len(s) > MAX_NAME_LEN:
        s = s[:MAX_NAME_LEN - 2] + ".."
    return s


def load_image(Image, ImageOps, path):
    """Oeffnet ein Bild robust. Gibt (Bild, Fehlertext) zurueck."""
    try:
        if path.stat().st_size == 0:
            return None, "Die Datei ist leer (0 Byte)."
        with Image.open(str(path)) as probe:
            probe.verify()
        im = Image.open(str(path))
        im.load()
    except Image.DecompressionBombError:
        return None, "Das Bild ist zu gross (ueber {} Mio. Pixel). Bitte vorher verkleinern.".format(
            MAX_SOURCE_PIXELS // 1_000_000)
    except MemoryError:
        return None, "Nicht genug Arbeitsspeicher auf dem PC fuer dieses Bild. Bitte vorher verkleinern."
    except Exception as e:
        return None, "Die Datei ist beschaedigt oder kein gueltiges Bild ({}).".format(
            type(e).__name__)
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    return im, None


def to_rgb(Image, im):
    if im.mode in ("I", "I;16", "I;16B", "I;16L", "F"):
        im = im.convert("F").point(lambda v: v / 256.0).convert("L")
    if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (0, 0, 0, 255))  # Transparenz -> schwarz
        im = Image.alpha_composite(bg, im)
    return im.convert("RGB")


def make_palette_image(Image, palette):
    flat = []
    for c in palette:
        flat += [(c >> 16) & 255, (c >> 8) & 255, c & 255]
    flat += flat[:3] * (256 - len(palette))  # Rest mit erster Farbe auffuellen
    pal = Image.new("P", (1, 1))
    pal.putpalette(flat)
    return pal


class Pipeline:
    """Gemeinsame Einstellungen fuer Skalieren, Verbessern und Farbreduktion."""

    def __init__(self, PIL, settings, palette):
        Image, ImageOps, ImageEnhance, ImageFilter = PIL
        self.Image, self.ImageOps = Image, ImageOps
        self.ImageEnhance, self.ImageFilter = ImageEnhance, ImageFilter
        self.settings = settings
        self.palette_len = len(palette)
        self.resample = getattr(Image, "Resampling", Image).LANCZOS
        dither_mode = getattr(Image, "Dither", Image)
        self.dither = dither_mode.FLOYDSTEINBERG if settings["dithering"] else dither_mode.NONE
        self.pal_img = make_palette_image(Image, palette)

    def render(self, rgb, size):
        """Skaliert aus dem ORIGINAL auf 'size', verbessert und reduziert auf die
        Geraetefarben. Ergebnis: RGB-Bild, das nur Geraetefarben enthaelt."""
        s = self.settings
        im = rgb.resize(size, self.resample, reducing_gap=3.0)
        if abs(s["farbsaettigung"] - 1.0) > 1e-3:
            im = self.ImageEnhance.Color(im).enhance(s["farbsaettigung"])
        if abs(s["kontrast"] - 1.0) > 1e-3:
            im = self.ImageEnhance.Contrast(im).enhance(s["kontrast"])
        if s["schaerfen"]:
            im = im.filter(self.ImageFilter.UnsharpMask(radius=1.0, percent=60, threshold=2))
        return im.quantize(palette=self.pal_img, dither=self.dither).convert("RGB")

    def estimate_bytes(self, im):
        colors = im.getcolors(self.palette_len + 1) or []
        bits = max(1, math.ceil(math.log2(max(2, len(colors)))))
        w, h = im.size
        return (w * h * bits + 7) // 8, len(colors)


def zoom_label(z):
    s = ("{:.2f}".format(z)).rstrip("0").rstrip(".")
    return s.replace(".", ",") + "x"


def tile_rect(i, j, tile, ox, oy, wz, hz):
    """Bereich (im gezoomten Bild) der Kachel in Spalte i, Zeile j.
    Muss exakt zur Berechnung in GalleryView.drawZoomed() passen."""
    x0 = max(i * tile, ox) - ox
    y0 = max(j * tile, oy) - oy
    x1 = min((i + 1) * tile, ox + wz) - ox
    y1 = min((j + 1) * tile, oy + hz) - oy
    return x0, y0, x1, y1


def grid_for(length, tile):
    """Kachelraster fuer eine Bildkante: Die Bildmitte liegt genau auf einer
    Rasterlinie, damit die Bildmitte beim Zoomen exakt angezeigt werden kann.
    Gibt (Anzahl Kacheln, Rand vor dem Bild) zurueck. Der Rand ist immer
    kleiner als eine Kachel, es entstehen also keine leeren Kacheln."""
    half = -(-((length + 1) // 2) // tile)       # Kacheln je Bildhaelfte
    return 2 * half, half * tile - length // 2


def make_zoom_levels(pipe, rgb, base_size, levels, tile, num):
    out = []
    bw, bh = base_size
    for li, z in enumerate(levels, start=1):
        wz, hz = max(1, int(round(bw * z))), max(1, int(round(bh * z)))
        zoomed = pipe.render(rgb, (wz, hz))
        cols, ox = grid_for(wz, tile)
        rows, oy = grid_for(hz, tile)
        tiles, est = [], 0
        check = pipe.Image.new("RGB", (wz, hz), (1, 2, 3))
        for j in range(rows):
            for i in range(cols):
                k = j * cols + i
                rect = tile_rect(i, j, tile, ox, oy, wz, hz)
                crop = zoomed.crop(rect)
                check.paste(crop, rect[:2])
                name = "z{:02d}_{}_{:02d}".format(num, li, k)
                crop.save(str(RES_PHOTOS_DIR / (name + ".png")), "PNG", optimize=True)
                est += pipe.estimate_bytes(crop)[0]
                tiles.append("Z{:02d}_{}_{:02d}".format(num, li, k))
        # Selbsttest: die Kacheln muessen das Zoombild lueckenlos und exakt abdecken
        from PIL import ImageChops
        if ImageChops.difference(check, zoomed).getbbox() is not None:
            raise BuildError("Interner Fehler: Zoomkacheln decken das Bild nicht exakt ab "
                             "(Bild {}, Stufe {}).".format(num, li))
        out.append({"z": z, "size": (wz, hz), "cols": cols, "rows": rows, "ox": ox, "oy": oy,
                    "tiles": tiles,
                    "est_bytes": est, "upscaled": wz > rgb.size[0] * 1.01})
    return out


def process_images(PIL, files, settings, screen, palette, factor):
    Image, ImageOps = PIL[0], PIL[1]
    pipe = Pipeline(PIL, settings, palette)
    tile = screen[0] // 2

    RES_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    # Nur die eigenen, frueher erzeugten Dateien entfernen.
    for old in RES_PHOTOS_DIR.iterdir():
        if old.is_file() and (re.fullmatch(r"(photo\d+|z\d+_\d+_\d+)\.png", old.name)
                              or old.name == "photos.xml"):
            old.unlink()

    entries, broken = [], []
    for path in files:
        im, err = load_image(Image, ImageOps, path)
        if err:
            broken.append((path.name, err))
            continue
        ow, oh = im.size
        num = len(entries) + 1
        try:
            rgb = to_rgb(Image, im)
            im.close()
            tw, th = target_size(ow, oh, screen, settings["anpassung"],
                                 settings["hochskalieren"], factor)
            q = pipe.render(rgb, (tw, th))
            res_name = "photo{:02d}.png".format(num)
            q.save(str(RES_PHOTOS_DIR / res_name), "PNG", optimize=True)
            est, ncolors = pipe.estimate_bytes(q)
            zooms = make_zoom_levels(pipe, rgb, (tw, th), settings["zoom_stufen"], tile, num)
            del rgb
        except MemoryError:
            broken.append((path.name, "Nicht genug Arbeitsspeicher auf dem PC fuer dieses Bild."))
            continue
        except Exception as e:
            broken.append((path.name, "Verarbeitung fehlgeschlagen ({}: {}).".format(
                type(e).__name__, e)))
            continue
        entries.append({
            "src": path, "res": res_name, "id": "Photo{:02d}".format(num),
            "name": safe_display_name(path), "orig": (ow, oh), "size": (tw, th),
            "colors": ncolors, "est_bytes": est, "image": q, "zooms": zooms,
            "zoom_bytes": sum(z["est_bytes"] for z in zooms),
        })
    return entries, broken


def write_resources(entries):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             "<!-- AUTOMATISCH ERZEUGT von tools/build.py - nicht von Hand aendern. -->",
             "<!-- Die Bilder sind bereits auf die Geraete-Farbpalette reduziert, -->",
             "<!-- deshalb wird beim Kompilieren kein weiteres Dithering angewendet. -->",
             "<!-- PhotoNN = Bild in normaler Groesse, ZNN_S_KK = Zoomkachel -->",
             "<!-- (Bild NN, Zoomstufe S, Kachel KK). -->",
             "<drawables>"]
    for e in entries:
        lines.append('    <bitmap id="{}" filename="{}" dithering="none" />'.format(e["id"], e["res"]))
        for z in e["zooms"]:
            for t in z["tiles"]:
                lines.append('    <bitmap id="{}" filename="{}.png" dithering="none" />'.format(
                    t, t.lower()))
    lines.append("</drawables>")
    (RES_PHOTOS_DIR / "photos.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def mc_string(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_photo_data(entries, settings, screen):
    ms = int(round(settings["diashow_sekunden"] * 1000))
    ids = ",\n            ".join("Rez.Drawables." + e["id"] for e in entries)
    names = ",\n            ".join(mc_string(e["name"]) for e in entries)
    widths = ", ".join(str(e["size"][0]) for e in entries)
    heights = ", ".join(str(e["size"][1]) for e in entries)
    labels = ", ".join(mc_string(zoom_label(z)) for z in [1.0] + settings["zoom_stufen"])

    branches = []
    for idx, e in enumerate(entries):
        for li, z in enumerate(e["zooms"], start=1):
            tile_ids = ", ".join("Rez.Drawables." + t for t in z["tiles"])
            branches.append(
                "        if (k == {k}) {{\n"
                "            return [{w}, {h}, {c}, {r}, {ox}, {oy}, [{ids}]];\n"
                "        }}".format(k=idx * 100 + li, w=z["size"][0], h=z["size"][1],
                                    c=z["cols"], r=z["rows"], ox=z["ox"], oy=z["oy"],
                                    ids=tile_ids))
    zoom_fn = "\n".join(branches) if branches else "        // Zoom ist ausgeschaltet."

    src = """// AUTOMATISCH ERZEUGT von tools/build.py - nicht von Hand aendern.
// Wird bei jedem Start von BUILD_APP.bat neu geschrieben.

import Toybox.Lang;

module PhotoData {{

    const SLIDESHOW_MS = {ms};
    const SHOW_INFO_AT_START = {info};

    // Touch-Schaltflaechen + / - nach dieser Zeit ausblenden (0 = nie).
    const CONTROLS_HIDE_MS = {hide_ms};

    // Displaygroesse, fuer die die Zoomkacheln erzeugt wurden,
    // und Kachelgroesse (halbe Displaybreite).
    const SCREEN = {screen};
    const TILE = {tile};

    function getIds() {{
        return [
            {ids}
        ];
    }}

    function getNames() {{
        return [
            {names}
        ];
    }}

    function getWidths() {{
        return [{widths}];
    }}

    function getHeights() {{
        return [{heights}];
    }}

    // Anzeigenamen der Zoomstufen; Eintrag 0 = 1x (normale Ansicht).
    function getZoomLabels() {{
        return [{labels}];
    }}

    // Zoomstufe lvl (1, 2, ...) von Bild img (0, 1, ...):
    // [Breite, Hoehe, Spalten, Zeilen, Rand links, Rand oben, [Kachel-IDs zeilenweise]]
    // Es wird nur die Liste der angefragten Stufe erzeugt (spart Speicher).
    function getZoomLevel(img, lvl) {{
        var k = img * 100 + lvl;
{zoom_fn}
        return null;
    }}
}}
""".format(ms=ms, info="true" if settings["info_beim_start"] else "false",
           hide_ms=int(round(settings["touch_ausblenden_sekunden"] * 1000)),
           screen=screen[0], tile=screen[0] // 2, ids=ids, names=names, widths=widths,
           heights=heights, labels=labels, zoom_fn=zoom_fn)
    PHOTO_DATA_MC.write_text(src, encoding="utf-8")


def compose_view(Image, entry, zoom_index, vx, vy, screen, cache=None):
    """Setzt einen Bildausschnitt genau so aus Kacheln zusammen, wie es die
    Uhr tut (gleiche Rechnung wie GalleryView.drawZoomed)."""
    z = entry["zooms"][zoom_index]
    num = int(entry["id"][5:])
    S, t = screen[0], screen[0] // 2
    cols, rows = z["cols"], z["rows"]
    ox, oy = z["ox"], z["oy"]
    view = Image.new("RGB", (S, S), (0, 0, 0))
    i0 = 0 if vx <= 0 else vx // t
    j0 = 0 if vy <= 0 else vy // t
    i1 = min(cols - 1, (vx + S - 1) // t)
    j1 = min(rows - 1, (vy + S - 1) // t)
    loaded = 0
    for j in range(j0, j1 + 1):
        for i in range(i0, i1 + 1):
            k = j * cols + i
            key = (num, zoom_index, k)
            if cache is not None and key in cache:
                tile_img = cache[key]
            else:
                with Image.open(str(RES_PHOTOS_DIR / "z{:02d}_{}_{:02d}.png".format(
                        num, zoom_index + 1, k))) as f:
                    tile_img = f.convert("RGB")
                if cache is not None:
                    cache[key] = tile_img
            view.paste(tile_img, (max(i * t, ox) - vx, max(j * t, oy) - vy))
            loaded += 1
    return view, loaded


def place_view(target, size, S, t):
    """Wie GalleryView.placeView()."""
    if size <= S:
        return int((size - S) / 2)
    v = max(0, int(target))
    v = ((v + t // 2) // t) * t
    return min(v, size - S)


def self_test_tiles(PIL, entries, settings, pipe_palette, screen):
    """Prueft fuer jedes Bild und jede Zoomstufe alle Ausschnitts-Positionen:
    Die aus Kacheln zusammengesetzte Ansicht muss pixelgenau dem direkt
    berechneten Ausschnitt entsprechen. Auf dem Raster (Tasten) duerfen nie
    mehr als 4, bei freien Positionen (Ziehen mit dem Finger) nie mehr als
    9 Kacheln gleichzeitig noetig sein."""
    Image = PIL[0]
    from PIL import ImageChops
    S, t = screen[0], screen[0] // 2
    checked, max_loaded, max_free = 0, 0, 0
    for e in entries:
        cache = {}
        for zi, z in enumerate(e["zooms"]):
            wz, hz = z["size"]
            pw, ph = z["cols"] * t, z["rows"] * t
            ox, oy = z["ox"], z["oy"]
            # Referenz: gezoomtes Gesamtbild aus den Kacheln (Kacheln sind
            # verlustfrei gespeichert) auf schwarzem Raster
            full = Image.new("RGB", (pw, ph), (0, 0, 0))
            num = int(e["id"][5:])
            for j in range(z["rows"]):
                for i in range(z["cols"]):
                    k = j * z["cols"] + i
                    with Image.open(str(RES_PHOTOS_DIR / "z{:02d}_{}_{:02d}.png".format(
                            num, zi + 1, k))) as ti:
                        x0, y0, x1, y1 = tile_rect(i, j, t, ox, oy, wz, hz)
                        if ti.size != (x1 - x0, y1 - y0):
                            raise BuildError("Interner Fehler: Kachel {} hat falsche Groesse.".format(k))
                        full.paste(ti.convert("RGB"), (x0 + ox, y0 + oy))
            def positions(size, step):
                if size <= S:
                    return [place_view(0, size, S, t)]
                pos = list(range(0, size - S + 1, step))
                if pos[-1] != size - S:
                    pos.append(size - S)
                return pos
            grid = set((vx, vy) for vy in positions(ph, t) for vx in positions(pw, t))
            # freie Positionen: krumme Schrittweite trifft alle Lagen relativ zum Raster
            free = set((vx, vy) for vy in positions(ph, 37) for vx in positions(pw, 37))
            for vx, vy in sorted(grid | free):
                    view, loaded = compose_view(Image, e, zi, vx, vy, screen, cache)
                    on_grid = (vx, vy) in grid and (pw <= S or vx % t == 0) and (ph <= S or vy % t == 0)
                    if on_grid:
                        max_loaded = max(max_loaded, loaded)
                    max_free = max(max_free, loaded)
                    ref = Image.new("RGB", (S, S), (0, 0, 0))
                    ref.paste(full.crop((max(0, vx), max(0, vy), min(pw, vx + S), min(ph, vy + S))),
                              (max(0, -vx), max(0, -vy)))
                    if ImageChops.difference(view, ref).getbbox() is not None:
                        raise BuildError("Interner Fehler im Zoom-Selbsttest (Bild {}, Stufe {}, "
                                         "Ausschnitt {},{}).".format(num, zi + 1, vx, vy))
                    checked += 1
    if max_loaded > 4 or max_free > 9:
        raise BuildError("Interner Fehler: Ein Ausschnitt braucht zu viele Kacheln ({} / {}).".format(
            max_loaded, max_free))
    return checked, max_loaded, max_free


def write_previews(PIL, entries, screen):
    """Erzeugt Vorschaubilder, wie die Bilder auf dem runden Display erscheinen."""
    Image = PIL[0]
    from PIL import ImageDraw
    PREVIEW_DIR.mkdir(exist_ok=True)
    for old in PREVIEW_DIR.glob("*.png"):
        old.unlink()
    sw, sh = screen
    zoom = 2
    mask = Image.new("L", (sw * zoom, sh * zoom), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, sw * zoom - 1, sh * zoom - 1), fill=255)

    def round_screen(screen_img):
        big = screen_img.resize((sw * zoom, sh * zoom), Image.NEAREST)
        out = Image.new("RGB", big.size, (60, 60, 60))
        out.paste(big, (0, 0), mask)
        return out

    tiles = []
    for e in entries:
        screen_img = Image.new("RGB", (sw, sh), (0, 0, 0))
        w, h = e["size"]
        screen_img.paste(e["image"], ((sw - w) // 2, (sh - h) // 2))
        out = round_screen(screen_img)
        out.save(str(PREVIEW_DIR / "{:02d}_{}.png".format(len(tiles) + 1, e["src"].stem)))
        tiles.append(out.resize((sw, sh), Image.LANCZOS))
    cols = min(5, len(tiles))
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (sw + 10) + 10, rows * (sh + 10) + 10), (30, 30, 30))
    for i, t in enumerate(tiles):
        sheet.paste(t, (10 + (i % cols) * (sw + 10), 10 + (i // cols) * (sh + 10)))
    sheet.save(str(PREVIEW_DIR / "00_uebersicht.png"))

    # Zoom-Vorschau fuer das erste Bild: Bildmitte in jeder Zoomstufe
    e = entries[0]
    if e["zooms"]:
        S, t = screen[0], screen[0] // 2
        row = [tiles[0]]
        for zi, z in enumerate(e["zooms"]):
            pw, ph = z["cols"] * t, z["rows"] * t
            ox, oy = z["ox"], z["oy"]
            vx = place_view(0.5 * z["size"][0] + ox - S // 2, pw, S, t)
            vy = place_view(0.5 * z["size"][1] + oy - S // 2, ph, S, t)
            view, _ = compose_view(Image, e, zi, vx, vy, screen)
            out = round_screen(view)
            out.save(str(PREVIEW_DIR / "zoom_{}_{}.png".format(
                e["src"].stem, zoom_label(z["z"]).replace(",", "_"))))
            row.append(out.resize((sw, sh), Image.LANCZOS))
        strip = Image.new("RGB", (len(row) * (sw + 10) + 10, sh + 20), (30, 30, 30))
        for i, im in enumerate(row):
            strip.paste(im, (10 + i * (sw + 10), 10))
        strip.save(str(PREVIEW_DIR / "00_zoom_uebersicht.png"))


def make_icon(PIL, icon_size):
    Image = PIL[0]
    if not ICON_MASTER.is_file():
        return
    try:
        with Image.open(str(ICON_MASTER)) as m:
            m = m.convert("RGBA")
            if ICON_FILE.is_file():
                with Image.open(str(ICON_FILE)) as cur:
                    if cur.size == tuple(icon_size):
                        return
            m.resize(tuple(icon_size), getattr(Image, "Resampling", Image).LANCZOS).save(str(ICON_FILE))
    except Exception as e:
        warn("Launcher-Icon konnte nicht angepasst werden ({}). Das vorhandene Icon wird verwendet."
             .format(e))


# ---------------------------------------------------------------------------
# Developer Key
# ---------------------------------------------------------------------------
def ensure_developer_key(settings):
    if settings["developer_key_pfad"]:
        p = Path(settings["developer_key_pfad"])
        if not p.is_file():
            raise BuildError("Der eingestellte Developer Key wurde nicht gefunden:\n  {}\n"
                             "Bitte 'developer_key_pfad' in einstellungen.ini pruefen oder leer lassen."
                             .format(p))
        return p, False
    if DEFAULT_KEY.is_file() and DEFAULT_KEY.stat().st_size > 0:
        return DEFAULT_KEY, False
    KEY_DIR.mkdir(exist_ok=True)
    info("Kein Developer Key vorhanden - es wird einmalig ein neuer erzeugt ...")
    try:
        ensure_package("cryptography", "cryptography")
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives import serialization
        key = rsa.generate_private_key(public_exponent=65537, key_size=4096)
        der = key.private_bytes(serialization.Encoding.DER,
                                serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption())
        DEFAULT_KEY.write_bytes(der)
        return DEFAULT_KEY, True
    except BuildError:
        pass
    except Exception as e:
        warn("Key-Erzeugung mit Python fehlgeschlagen ({}).".format(e))
    openssl = shutil.which("openssl")
    if openssl:
        pem = KEY_DIR / "developer_key.pem"
        try:
            subprocess.run([openssl, "genrsa", "-out", str(pem), "4096"], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run([openssl, "pkcs8", "-topk8", "-inform", "PEM", "-outform", "DER",
                            "-in", str(pem), "-out", str(DEFAULT_KEY), "-nocrypt"], check=True)
            return DEFAULT_KEY, True
        except (OSError, subprocess.CalledProcessError):
            pass
    raise BuildError(
        "Es konnte kein Developer Key erzeugt werden.\n"
        "Loesung A: Internetverbindung herstellen und BUILD_APP.bat erneut starten\n"
        "           (das Paket 'cryptography' wird dann automatisch installiert).\n"
        "Loesung B: In Visual Studio Code mit der Monkey C Extension den Befehl\n"
        "           'Monkey C: Generate a Developer Key' ausfuehren und den Pfad zur\n"
        "           .der-Datei in einstellungen.ini unter 'developer_key_pfad' eintragen.")


# ---------------------------------------------------------------------------
# Kompilieren
# ---------------------------------------------------------------------------
ERROR_HINTS = [
    (r"(invalid|unknown|not a valid|no such).{0,40}device|device.{0,40}(not found|not installed|invalid)",
     "Das Geraeteprofil fehlt im SDK. Bitte im SDK Manager unter 'Devices'\n"
     "das Geraet herunterladen (fenix 7X bzw. das in einstellungen.ini gewaehlte)."),
    (r"private key|developer key|signing key|unable to sign|keyspec|invalid key",
     "Problem mit dem Developer Key. Loesung: den Ordner 'developer_key' umbenennen\n"
     "(z. B. in 'developer_key_alt') und BUILD_APP.bat erneut starten - es wird ein\n"
     "neuer Key erzeugt."),
    (r"undefined symbol|cannot find symbol|could not find symbol|not available|not supported|"
     r"api level|minapilevel",
     "Eine verwendete Garmin-Funktion ist fuer dieses Geraet/SDK nicht verfuegbar\n"
     "(nicht unterstuetzte API). Bitte das SDK im SDK Manager aktualisieren."),
    (r"outofmemory|java heap|could not reserve|could not create the java virtual machine",
     "Java hat nicht genug Arbeitsspeicher. Andere Programme schliessen und erneut versuchen."),
    (r"(java|javaw).{0,30}(not recognized|nicht erkannt|not found|nicht gefunden)|"
     r"no java runtime|unable to locate a java",
     "Java wurde nicht gefunden. Bitte Java installieren (siehe README_DE.txt)."),
    (r"\.png|bitmap|image",
     "Problem mit einer Bilddatei. Bitte das betroffene Bild in photos/ pruefen oder\n"
     "durch eine andere Datei ersetzen."),
]


def compile_app(monkeyc, key):
    BIN_DIR.mkdir(exist_ok=True)
    if PRG_FILE.exists():
        PRG_FILE.unlink()
    cmd = [str(monkeyc), "-d", DEVICE_ID, "-f", str(JUNGLE), "-o", str(PRG_FILE),
           "-y", str(key), "-r", "-w"]
    info("Compiler: {}".format(monkeyc))
    try:
        result = subprocess.run(cmd, cwd=str(PROJECT), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, universal_newlines=True,
                                encoding="utf-8", errors="replace")
    except OSError as e:
        raise BuildError("Der Compiler konnte nicht gestartet werden ({}).\n"
                         "Ist das SDK vollstaendig installiert und Java vorhanden?".format(e))
    output = result.stdout or ""
    lines = [l for l in output.splitlines() if l.strip()]
    for l in lines[-40:]:
        say("    | " + l)
    if result.returncode != 0 or not PRG_FILE.is_file() or PRG_FILE.stat().st_size == 0:
        hints = []
        # Nur die eigentlichen Fehlerzeilen auswerten (sonst die ganze Ausgabe)
        err_lines = [l for l in lines if re.search(r"error|fehler|exception", l, re.I)]
        low = "\n".join(err_lines or lines).lower()
        for pattern, hint in ERROR_HINTS:
            if re.search(pattern, low) and hint not in hints:
                hints.append(hint)
        msg = "Das Kompilieren ist fehlgeschlagen (Rueckgabewert {}).\n".format(result.returncode)
        if hints:
            msg += "Wahrscheinliche Ursache:\n- " + "\n- ".join(h.replace("\n", "\n  ") for h in hints)
        else:
            msg += ("Die genaue Meldung steht oben in den Zeilen mit '|'.\n"
                    "Tipp: README_DE.txt, Abschnitt 'Fehlerbehebung'.")
        raise BuildError(msg)


# ---------------------------------------------------------------------------
# Hauptablauf
# ---------------------------------------------------------------------------
def kb(n):
    return "{:,.0f} KB".format(n / 1024.0).replace(",", "'")


def update_manifest(device_id):
    """Traegt das gewaehlte Geraet in manifest.xml ein (nur die Produkt-ID)."""
    try:
        text = MANIFEST.read_text(encoding="utf-8")
    except OSError:
        raise BuildError("manifest.xml fehlt oder ist nicht lesbar. Bitte das Projekt neu entpacken.")
    new, n = re.subn(r'<iq:product id="[^"]*"\s*/>', '<iq:product id="{}"/>'.format(device_id), text)
    if n != 1:
        raise BuildError("manifest.xml wurde veraendert und enthaelt nicht genau ein Geraet.\n"
                         "Bitte die Original-manifest.xml aus dem ZIP wiederherstellen.")
    if new != text:
        MANIFEST.write_text(new, encoding="utf-8")


def too_big_message(est, settings):
    return ("Die App waere etwa {} gross (Sicherheitswert max_app_kb: {} KB).\n"
            "Die Zoomkacheln brauchen viel Platz. Moeglichkeiten in einstellungen.ini:\n"
            "  - weniger Bilder in den Ordner 'photos' legen\n"
            "  - hoechste Zoomstufe weglassen, z. B.  zoom_stufen = 1.5, 2, 3\n"
            "  - 'anpassung = kreis' verwenden (kleinere Grundbilder)\n"
            "  - 'max_app_kb' erhoehen (auf eigenes Risiko, siehe README_DE.txt)\n"
            "  - Zoom ausschalten:  zoom = nein".format(kb(est), settings["max_app_kb"]))


def run_simulator(settings):
    """Startet den Connect IQ Simulator des SDK und laedt die fertige App."""
    headline("Photo Gallery im Garmin-Simulator testen ({})".format(DEVICE_NAME))
    if not PRG_FILE.is_file():
        raise BuildError("bin\\PhotoGallery.prg fehlt. Bitte zuerst BUILD_APP.bat ausfuehren.")
    monkeyc = find_monkeyc(settings)
    if monkeyc is None:
        raise BuildError(SDK_HELP)
    bindir = monkeyc.parent
    ext = ".bat" if monkeyc.suffix.lower() == ".bat" else ""
    sim = bindir / ("connectiq" + ext)
    monkeydo = bindir / ("monkeydo" + ext)
    for f in (sim, monkeydo):
        if not f.is_file():
            raise BuildError("Im SDK fehlt {}. Bitte das SDK im SDK Manager neu installieren.".format(f.name))
    info("Starte den Simulator ...")
    try:
        subprocess.Popen([str(sim)], cwd=str(bindir))
    except OSError as e:
        raise BuildError("Der Simulator konnte nicht gestartet werden ({}).".format(e))
    import time
    time.sleep(8)
    info("Lade die App in den Simulator ...")
    for attempt in range(3):
        r = subprocess.run([str(monkeydo), str(PRG_FILE), DEVICE_ID], cwd=str(PROJECT))
        if r.returncode == 0:
            break
        time.sleep(5)
    else:
        raise BuildError("Die App konnte nicht in den Simulator geladen werden.\n"
                         "Tipp: Simulator-Fenster offen lassen und TEST_SIMULATOR.bat erneut starten.")
    info("")
    info("Die App laeuft im Simulator. Tasten: auf die Knoepfe der abgebildeten Uhr klicken.")
    info("Speicher pruefen: im Simulator-Menue 'File' -> 'View Memory'.")
    return 0


def main():
    global DEVICE_ID, DEVICE_NAME
    parser = argparse.ArgumentParser(description="Photo Gallery Build")
    parser.add_argument("--nur-bilder", action="store_true",
                        help="Nur Bilder verarbeiten, nicht kompilieren")
    parser.add_argument("--simulator", action="store_true",
                        help="Fertige App im Connect IQ Simulator starten")
    args = parser.parse_args()
    if args.simulator:
        settings = load_settings()
        DEVICE_ID = settings["geraet"]
        DEVICE_NAME = DEVICES[DEVICE_ID]["name"]
        return run_simulator(settings)
    total = 6 if args.nur_bilder else 8

    headline("Photo Gallery fuer Garmin - App erstellen")

    step(1, total, "Einstellungen lesen")
    settings = load_settings()
    DEVICE_ID = settings["geraet"]
    DEVICE_NAME = DEVICES[DEVICE_ID]["name"]
    zoom_on = bool(settings["zoom_stufen"])
    info("Geraet: {} ({})".format(DEVICE_NAME, DEVICE_ID))
    info("Anpassung: {}, max. Bilder: {}, Dithering: {}, Diashow: {} s".format(
        settings["anpassung"], settings["max_bilder"], "ja" if settings["dithering"] else "nein",
        settings["diashow_sekunden"]))
    info("Zoom: {}".format(", ".join(zoom_label(z) for z in [1.0] + settings["zoom_stufen"])
                           if zoom_on else "aus"))
    update_manifest(DEVICE_ID)

    step(2, total, "Python-Pakete pruefen")
    ensure_package("PIL", "Pillow")
    from PIL import Image, ImageOps, ImageEnhance, ImageFilter
    import PIL as _pil
    Image.MAX_IMAGE_PIXELS = MAX_SOURCE_PIXELS
    PIL = (Image, ImageOps, ImageEnhance, ImageFilter)
    info("Pillow {} ist bereit.".format(getattr(_pil, "__version__", "?")))

    step(3, total, "Bilder im Ordner 'photos' suchen")
    files = find_photos(settings["max_bilder"])
    info("{} Bild(er) gefunden (alphabetisch sortiert):".format(len(files)))
    for i, f in enumerate(files, 1):
        info("  {:2d}. {}".format(i, f.name))

    step(4, total, "Garmin SDK und Geraeteprofil '{}' pruefen".format(DEVICE_ID))
    monkeyc = None if args.nur_bilder else find_monkeyc(settings)
    device_dir = find_device_dir()
    prof = read_device_profile(device_dir)
    if not args.nur_bilder:
        if monkeyc is None:
            raise BuildError(SDK_HELP)
        info("SDK-Compiler gefunden: {}".format(monkeyc))
        if device_dir is None:
            raise BuildError(
                "Das Geraeteprofil '{0}' ist nicht installiert.\n"
                "Loesung: SDK Manager starten -> Bereich 'Devices' -> '{1}' suchen ->\n"
                "genau dieses Modell herunterladen. Danach BUILD_APP.bat erneut starten."
                .format(DEVICE_ID, DEVICE_NAME.replace("Fenix", "fenix")))
        if not (shutil.which("java") or os.environ.get("JAVA_HOME")):
            warn("Java wurde nicht gefunden. Der Garmin-Compiler benoetigt Java.\n"
                 "Falls das Kompilieren gleich fehlschlaegt: Java installieren\n"
                 "(siehe README_DE.txt, Abschnitt 'Einmalige Vorbereitung').")
    if device_dir is not None:
        info("Geraeteprofil: {} (gelesen: {})".format(device_dir, ", ".join(prof["files"]) or "-"))
    screen = prof["screen"] or DEVICES[DEVICE_ID]["screen"]
    if screen[0] != screen[1] or screen[0] % 2:
        raise BuildError("Unerwartete Displaygroesse {}x{} - dieses Projekt unterstuetzt nur runde\n"
                         "Displays mit gerader Pixelzahl (Fenix 7 / 7X).".format(*screen))
    palette = prof["palette"] or default_palette()
    icon_size = prof["icon"] or FALLBACK_ICON
    info("Display: {} x {} Pixel {}".format(screen[0], screen[1],
         "(laut SDK)" if prof["screen"] else "(Standardwert, Profil nicht gelesen)"))
    info("Farbpalette: {} Farben {}".format(len(palette),
         "(laut SDK)" if prof["palette"] else "(Standard-64-Farben-Palette)"))
    if prof["memory"]:
        info("Speichergrenze fuer Watch-Apps laut SDK: {}".format(kb(prof["memory"])))
    else:
        info("Speichergrenze fuer Watch-Apps: im Geraeteprofil nicht gefunden"
             + (" (kein SDK-Zugriff)." if device_dir is None else "."))
    tile = screen[0] // 2
    # Hoechstens 9 Kacheln (3 x 3 beim Ziehen) = 2,25 Displays gleichzeitig geladen
    peak_zoom = (screen[0] * screen[1] * 9) // 4

    factor = 1.0
    entries = None
    for round_no in range(MAX_SHRINK_ROUNDS + 1):
        step(5, total, "Bilder optimieren" + ("" if factor == 1.0 else
                                              " (verkleinert auf {:.0%})".format(factor)))
        if zoom_on:
            info("Zoomkacheln werden aus den Originalfotos erzeugt - das dauert etwas ...")
        entries, broken = process_images(PIL, files, settings, screen, palette, factor)
        for name, err in broken:
            warn("'{}' wird uebersprungen: {}".format(name, err))
        if not entries:
            raise BuildError("Keines der Bilder konnte verarbeitet werden (alle beschaedigt oder\n"
                             "ungueltig). Bitte gueltige PNG-Dateien in den Ordner 'photos' kopieren.")
        base_total = sum(e["est_bytes"] for e in entries)
        zoom_total = sum(e["zoom_bytes"] for e in entries)
        est_total = base_total + zoom_total
        biggest = max(max(e["est_bytes"] for e in entries), peak_zoom if zoom_on else 0)
        for i, e in enumerate(entries, 1):
            ztxt = ""
            if e["zooms"]:
                ztxt = "  Zoom: {} Kacheln".format(sum(len(z["tiles"]) for z in e["zooms"]))
                if any(z["upscaled"] for z in e["zooms"]):
                    ztxt += " (Original zu klein fuer hohe Zoomstufen)"
            info("{:2d}. {:<20} {:>5}x{:<5} -> {:>3}x{:<3}{}".format(
                i, e["src"].name[:20], e["orig"][0], e["orig"][1], e["size"][0], e["size"][1], ztxt))
        info("Geschaetzte Groesse: Bilder {}, Zoomkacheln {}, gesamt {}".format(
            kb(base_total), kb(zoom_total), kb(est_total)))
        info("Hoechster Bildspeicher auf der Uhr: ca. {} (beim Ziehen, 9 Kacheln);".format(kb(biggest)))
        if zoom_on:
            info("normale Ansicht und Tasten: ca. {}.".format(kb(screen[0] * screen[1])))

        # Vorab-Pruefungen gegen Grenzwerte
        need_shrink = False
        if prof["memory"] and biggest > prof["memory"] * 0.5:
            warn("Ein Bild bzw. ein Zoom-Ausschnitt belegt mehr als die Haelfte des App-Speichers laut SDK.")
            need_shrink = True
        if est_total > settings["max_app_kb"] * 1024 * 0.9:
            if zoom_on:
                raise BuildError(too_big_message(est_total, settings))
            warn("Die Bilder sind zusammen groesser als der Sicherheitswert max_app_kb.")
            need_shrink = True
        if need_shrink and round_no < MAX_SHRINK_ROUNDS and factor > MIN_SCALE_FACTOR:
            factor = max(MIN_SCALE_FACTOR, factor * 0.85)
            continue

        write_resources(entries)
        write_photo_data(entries, settings, screen)
        make_icon(PIL, icon_size)
        if zoom_on:
            checked, max_tiles, max_free = self_test_tiles(PIL, entries, settings, palette, screen)
            info("Zoom-Selbsttest bestanden: {} Ausschnitte pixelgenau geprueft, max. {} Kacheln\n"
                 "gleichzeitig (Tasten) bzw. {} Kacheln (Ziehen mit dem Finger).".format(
                     checked, max_tiles, max_free))
        write_previews(PIL, entries, screen)
        n_res = len(entries) + sum(len(z["tiles"]) for e in entries for z in e["zooms"])
        info("Ressourcen erzeugt: resources\\photos\\ ({} Bilder, {} Bilddateien)".format(
            len(entries), n_res))
        info("Vorschau erzeugt:   vorschau\\00_uebersicht.png" +
             (", vorschau\\00_zoom_uebersicht.png" if zoom_on else ""))

        if args.nur_bilder:
            step(6, total, "Fertig (nur Bilder, ohne Kompilieren)")
            return 0

        step(6, total, "Developer Key pruefen")
        key, created = ensure_developer_key(settings)
        info(("Neuer Developer Key erzeugt: {}" if created else "Developer Key: {}").format(key))

        step(7, total, "App kompilieren (mit vielen Zoomkacheln kann das mehrere Minuten dauern)")
        compile_app(monkeyc, key)
        size = PRG_FILE.stat().st_size

        step(8, total, "Groesse der App pruefen")
        info("PhotoGallery.prg: {} (Sicherheitswert: {} KB)".format(kb(size), settings["max_app_kb"]))
        if size <= settings["max_app_kb"] * 1024:
            break
        if zoom_on:
            PRG_FILE.unlink()
            raise BuildError(too_big_message(size, settings))
        if round_no >= MAX_SHRINK_ROUNDS or factor <= MIN_SCALE_FACTOR:
            PRG_FILE.unlink()
            raise BuildError(
                "Die App ist mit {} groesser als der Sicherheitswert von {} KB,\n"
                "obwohl die Bilder bereits verkleinert wurden.\n"
                "Loesung: weniger Bilder verwenden, 'anpassung = kreis' einstellen oder\n"
                "'max_app_kb' in einstellungen.ini erhoehen.".format(kb(size), settings["max_app_kb"]))
        new_factor = max(MIN_SCALE_FACTOR,
                         factor * min(0.9, math.sqrt(settings["max_app_kb"] * 1024.0 / size) * 0.95))
        warn("App zu gross - Bilder werden verkleinert und die App neu kompiliert.")
        factor = new_factor

    headline("FERTIG - die App wurde erfolgreich erstellt")
    info("Datei:   {}".format(PRG_FILE))
    info("Geraet:  {}".format(DEVICE_NAME))
    info("Groesse: {}   Bilder: {}".format(kb(PRG_FILE.stat().st_size), len(entries)))
    info("")
    info("Naechster Schritt: Uhr per USB anschliessen und INSTALL_APP.bat starten.")
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except BuildError as e:
        headline("FEHLER")
        for line in str(e).splitlines():
            say("  " + line)
        code = 1
    except KeyboardInterrupt:
        say("\nAbgebrochen.")
        code = 1
    except Exception as e:  # unerwartet: trotzdem verstaendlich melden
        import traceback
        headline("UNERWARTETER FEHLER")
        say("  " + "{}: {}".format(type(e).__name__, e))
        say("  Technische Details:")
        for line in traceback.format_exc().splitlines():
            say("    " + line)
        code = 1
    sys.exit(code)
