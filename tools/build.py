#!/usr/bin/env python3
"""Photo Gallery for Garmin Fenix 7 / 7X: image processing, zoom tiles and build."""

import sys

if sys.version_info < (3, 8):
    print("ERROR: Python 3.8 or newer is required. Installed: " + sys.version.split()[0] + ".")
    print("Please install the current version from https://www.python.org/downloads/")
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n  # noqa: E402

try:
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
except Exception:
    pass

# Constants
PROJECT = Path(os.environ["PG_PROJECT"]) if os.environ.get("PG_PROJECT") else Path(__file__).resolve().parent.parent
PHOTOS_DIR = PROJECT / "photos"
CROP_FILE = PHOTOS_DIR / ".zuschnitt.json"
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

FACE_DIR = PROJECT / "face"
FACE_RES_DIR = FACE_DIR / "resources" / "photos"
FACE_DATA_MC = FACE_DIR / "source" / "FaceData.mc"
FACE_JUNGLE = FACE_DIR / "monkey.jungle"
FACE_MANIFEST = FACE_DIR / "manifest.xml"
FACE_ICON = FACE_DIR / "resources" / "drawables" / "launcher_icon.png"
FACE_PRG = PROJECT / "bin" / "PhotoFace.prg"
FACE_SEL_FILE = PHOTOS_DIR / ".zifferblatt.json"
FACE_FIELDS = {"zeit": 1, "datum": 2, "akku": 3, "schritte": 4, "puls": 5, "text": 6}
FACE_MAX = 10

DEVICES = {
    "fenix7x": {"name": "Fenix 7X", "screen": (280, 280), "match": r"f.nix\s*7\s*x"},
    "fenix7": {"name": "Fenix 7", "screen": (260, 260), "match": r"f.nix\s*7"},
}
FALLBACK_ICON = (40, 40)
DEVICE_ID = "fenix7x"
DEVICE_NAME = "Fenix 7X"
SUPPORTED_EXT = (".png", ".jpg", ".jpeg")
MAX_SOURCE_PIXELS = 250_000_000
MAX_NAME_LEN = 18
MIN_SCALE_FACTOR = 0.5
MAX_SHRINK_ROUNDS = 3


class BuildError(Exception):
    def __init__(self, msg, key=None, **kw):
        super().__init__(msg)
        self.key = key
        self.kw = kw


# Output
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
        say(("  WARNING: " if i == 0 else "           ") + line)


def info(text):
    for line in text.splitlines():
        say("  " + line)


# Settings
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
    "sprache": "",
    "zifferblatt": "nein",
    "zb_farbe": "farbe",
    "zb_modus": "fest",
    "zb_intervall": "15",
    "zb_felder": "zeit, datum, akku",
    "zb_text": "",
    "zb_position": "mitte",
}


def _bool(value, key):
    v = value.strip().lower()
    if v in ("ja", "j", "yes", "y", "true", "1", "an", "ein"):
        return True
    if v in ("nein", "n", "no", "false", "0", "aus"):
        return False
    raise BuildError("Setting '{}' in einstellungen.ini must be 'ja' or 'nein' "
                     "(found: '{}').".format(key, value), "settings")


def _number(value, key, lo, hi, cast=float):
    try:
        n = cast(value.strip().replace(",", "."))
    except ValueError:
        raise BuildError("Setting '{}' in einstellungen.ini is not a valid number "
                         "(found: '{}').".format(key, value), "settings")
    if not (lo <= n <= hi):
        raise BuildError("Setting '{}' must be between {} and {} (found: {})."
                         .format(key, lo, hi, n), "settings")
    return n


def load_settings():
    raw = dict(DEFAULTS)
    if SETTINGS_FILE.exists():
        cp = configparser.ConfigParser(inline_comment_prefixes=(";", "#"), interpolation=None)
        try:
            cp.read(str(SETTINGS_FILE), encoding="utf-8-sig")
        except (configparser.Error, UnicodeDecodeError) as e:
            raise BuildError("einstellungen.ini is damaged and cannot be read:\n" + str(e), "settings")
        if cp.has_section("galerie"):
            for k, v in cp.items("galerie"):
                if k in raw:
                    raw[k] = v
                else:
                    warn("Unknown setting '{}' in einstellungen.ini is ignored.".format(k))
    else:
        warn("einstellungen.ini is missing - using defaults.")

    mode = raw["anpassung"].strip().lower()
    if mode not in ("kreis", "mittel", "voll"):
        raise BuildError("Setting 'anpassung' must be 'kreis', 'mittel' or 'voll' "
                         "(found: '{}').".format(raw["anpassung"]), "settings")
    device = raw["geraet"].strip().lower().replace(" ", "").replace("-", "")
    if device not in DEVICES:
        raise BuildError("Setting 'geraet' must be 'fenix7x' or 'fenix7' "
                         "(found: '{}').".format(raw["geraet"]), "settings")
    zoom = _bool(raw["zoom"], "zoom")
    levels = []
    if zoom:
        text = raw["zoom_stufen"].strip()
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
            raise BuildError("Setting 'zoom_stufen' contains no valid zoom level "
                             "(example: zoom_stufen = 1.5, 2, 3, 4).", "settings")
        if len(levels) > 6:
            raise BuildError("At most 6 zoom levels are possible (setting 'zoom_stufen').", "settings")
    face_mode = raw["zb_farbe"].strip().lower()
    if face_mode not in ("farbe", "grau", "sw"):
        raise BuildError("Setting 'zb_farbe' must be 'farbe', 'grau' or 'sw' (found: '{}')."
                         .format(raw["zb_farbe"]), "settings")
    face_pos = raw["zb_position"].strip().lower()
    if face_pos not in ("oben", "mitte", "unten"):
        raise BuildError("Setting 'zb_position' must be 'oben', 'mitte' or 'unten' (found: '{}')."
                         .format(raw["zb_position"]), "settings")
    face_fields = [f.strip().lower() for f in re.split(r"[,;\s]+", raw["zb_felder"]) if f.strip()]
    for f in face_fields:
        if f not in FACE_FIELDS:
            raise BuildError("Unknown field '{}' in 'zb_felder' (allowed: {}).".format(
                f, ", ".join(FACE_FIELDS)), "settings")
    return {
        "zifferblatt": _bool(raw["zifferblatt"], "zifferblatt"),
        "zb_farbe": face_mode,
        "zb_diashow": raw["zb_modus"].strip().lower() == "diashow",
        "zb_intervall": int(_number(raw["zb_intervall"], "zb_intervall", 1, 1440, int)),
        "zb_felder": list(dict.fromkeys(face_fields)),
        "zb_text": raw["zb_text"].strip().strip('"')[:30],
        "zb_position": face_pos,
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
        "sprache": i18n.resolve(raw["sprache"]),
    }


# Python packages
def ensure_package(module, pip_name):
    try:
        return importlib.import_module(module)
    except ImportError:
        pass
    say("  {} is not installed yet. Installing (once, needs internet) ...".format(pip_name))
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
        "The Python package '{0}' could not be installed.\n"
        "Possible causes: no internet connection or pip missing.\n"
        "Fix: open a command prompt and run:\n"
        "    py -m pip install {0}".format(pip_name), "package", name=pip_name)


# Photos
def natural_key(name):
    parts = re.split(r"(\d+)", name.lower())
    return [int(p) if p.isdigit() else p for p in parts]


def find_photos(max_count):
    if not PHOTOS_DIR.is_dir():
        PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
        raise BuildError("The folder 'photos' was missing and has just been created.\n"
                         "Please copy pictures into it and start again.\n"
                         "Folder: {}".format(PHOTOS_DIR), "no_photos")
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
        warn("These files are not PNG/JPG pictures and are ignored:\n  "
             + "\n  ".join(sorted(ignored)))
    if not files:
        raise BuildError("No picture found in the folder 'photos'.\n"
                         "Please copy 1 to {} pictures into it and start again.\n"
                         "Folder: {}".format(max_count, PHOTOS_DIR), "no_photos")
    skipped = []
    if len(files) > max_count:
        skipped = files[max_count:]
        files = files[:max_count]
        warn("Too many pictures: {} found, {} allowed (setting max_bilder).\n"
             "Using the first {} in alphabetical order.\n"
             "Not used: {}".format(len(files) + len(skipped), max_count, max_count,
                                          ", ".join(p.name for p in skipped)))
    return files


# SDK and device profile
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
        raise BuildError("No compiler (bin\\monkeyc.bat) found in the configured SDK path:\n"
                         "  {}\nPlease check 'sdk_pfad' in einstellungen.ini or leave it empty."
                         .format(settings["sdk_pfad"]), "sdk_missing")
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


SDK_HELP = """The Garmin Connect IQ SDK was not found.

One-time setup (about 15 minutes):
  1. Open https://developer.garmin.com/connect-iq/sdk/
  2. Download and start the "SDK Manager" for Windows.
  3. Sign in with your Garmin account (the same as for Garmin Connect).
  4. In "SDK": download the latest version and use it as the current SDK.
  5. In "Devices": search for "fenix 7X" (or the model set in
     einstellungen.ini) and download exactly this device.
  6. Start again."""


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
            warn("{} in the device profile is not readable.".format(fname))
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
    levels = (0x00, 0x55, 0xAA, 0xFF)
    return [(r << 16) | (g << 8) | b for r in levels for g in levels for b in levels]


# Image processing
def target_size(w, h, screen, mode, upscale, factor):
    sw, sh = screen
    diameter = min(sw, sh)
    s_circle = diameter / math.hypot(w, h)
    s_box = min(sw / w, sh / h)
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
    name = re.sub(r"^\d{1,3}_(?=.)", "", path.stem).replace("_", " ")
    out = []
    for ch in name:
        if ch in '"\\':
            continue
        if 32 <= ord(ch) <= 126 or ch in "äöüÄÖÜéèàçâêôîûÉÈÀ":
            out.append(ch)
        else:
            out.append("_")
    s = "".join(out).strip() or "Photo"
    if len(s) > MAX_NAME_LEN:
        s = s[:MAX_NAME_LEN - 2] + ".."
    return s


def crop_key(path):
    return re.sub(r"^\d{1,3}_(?=.)", "", Path(path).name)


def valid_crop(c):
    if not isinstance(c, dict):
        return None
    try:
        x, y, w, h = (float(c[k]) for k in ("x", "y", "w", "h"))
    except (KeyError, TypeError, ValueError):
        return None
    if not all(math.isfinite(v) for v in (x, y, w, h)):
        return None
    x, y = min(max(x, 0.0), 1.0), min(max(y, 0.0), 1.0)
    w, h = min(w, 1.0 - x), min(h, 1.0 - y)
    if w < 0.01 or h < 0.01:
        return None
    if x < 1e-4 and y < 1e-4 and w > 0.9999 and h > 0.9999:
        return None
    return {"x": x, "y": y, "w": w, "h": h}


def load_crops():
    if not CROP_FILE.is_file():
        return {}
    try:
        data = json.loads(CROP_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        warn("photos/.zuschnitt.json is not readable - pictures are used without cropping.")
        return {}
    out = {}
    if isinstance(data, dict):
        for k, v in data.items():
            c = valid_crop(v)
            if c:
                out[str(k)] = c
    return out


def apply_crop(im, crop):
    if not crop:
        return im
    W, H = im.size
    x0 = int(round(crop["x"] * W))
    y0 = int(round(crop["y"] * H))
    x1 = int(round((crop["x"] + crop["w"]) * W))
    y1 = int(round((crop["y"] + crop["h"]) * H))
    x0, y0 = min(max(0, x0), W - 1), min(max(0, y0), H - 1)
    x1, y1 = min(max(x0 + 8, x1), W), min(max(y0 + 8, y1), H)
    return im.crop((x0, y0, x1, y1))


CROPS = {}


def load_image(Image, ImageOps, path):
    """Open a picture. Returns (image, error)."""
    try:
        if path.stat().st_size == 0:
            return None, "The file is empty (0 bytes)."
        with Image.open(str(path)) as probe:
            probe.verify()
        im = Image.open(str(path))
        im.load()
    except Image.DecompressionBombError:
        return None, "The picture is too large (over {} million pixels). Please make it smaller first.".format(
            MAX_SOURCE_PIXELS // 1_000_000)
    except MemoryError:
        return None, "Not enough memory on this PC for this picture. Please make it smaller first."
    except Exception as e:
        return None, "The file is damaged or not a valid picture ({}).".format(
            type(e).__name__)
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    crop = CROPS.get(crop_key(path))
    if crop:
        im = apply_crop(im, crop)
    return im, None


def to_rgb(Image, im):
    if im.mode in ("I", "I;16", "I;16B", "I;16L", "F"):
        im = im.convert("F").point(lambda v: v / 256.0).convert("L")
    if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
        im = Image.alpha_composite(bg, im)
    return im.convert("RGB")


def make_palette_image(Image, palette):
    flat = []
    for c in palette:
        flat += [(c >> 16) & 255, (c >> 8) & 255, c & 255]
    flat += flat[:3] * (256 - len(palette))
    pal = Image.new("P", (1, 1))
    pal.putpalette(flat)
    return pal


class Pipeline:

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


def zoom_label(z, lang="de"):
    s = ("{:.2f}".format(z)).rstrip("0").rstrip(".")
    return (s if lang == "en" else s.replace(".", ",")) + "x"


def tile_rect(i, j, tile, ox, oy, wz, hz):
    """Area of tile (i, j) in the zoomed picture."""
    x0 = max(i * tile, ox) - ox
    y0 = max(j * tile, oy) - oy
    x1 = min((i + 1) * tile, ox + wz) - ox
    y1 = min((j + 1) * tile, oy + hz) - oy
    return x0, y0, x1, y1


def grid_for(length, tile):
    half = -(-((length + 1) // 2) // tile)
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
        from PIL import ImageChops
        if ImageChops.difference(check, zoomed).getbbox() is not None:
            raise BuildError("Internal error: zoom tiles do not cover the picture exactly "
                             "(picture {}, level {}).".format(num, li))
        out.append({"z": z, "size": (wz, hz), "cols": cols, "rows": rows, "ox": ox, "oy": oy,
                    "tiles": tiles,
                    "est_bytes": est, "upscaled": wz > rgb.size[0] * 1.01})
    return out


def process_images(PIL, files, settings, screen, palette, factor):
    Image, ImageOps = PIL[0], PIL[1]
    pipe = Pipeline(PIL, settings, palette)
    tile = screen[0] // 2

    RES_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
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
            broken.append((path.name, "Not enough memory on this PC for this picture."))
            continue
        except Exception as e:
            broken.append((path.name, "Processing failed ({}: {}).".format(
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
             "<!-- Generated by tools/build.py -->",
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
    lang = settings["sprache"]
    labels = ", ".join(mc_string(zoom_label(z, lang)) for z in [1.0] + settings["zoom_stufen"])
    texts = "\n".join("    const TXT_{} = {};".format(k[2:].upper(), mc_string(i18n.tr(k, lang)))
                      for k in ("w_no_photos", "w_info_on", "w_info_off", "w_slideshow_start",
                                "w_slideshow_stop", "w_auto", "w_pan_v", "w_pan_h", "w_zoom"))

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
    zoom_fn = "\n".join(branches) if branches else ""

    src = """// Generated by tools/build.py

import Toybox.Lang;

module PhotoData {{

    const SLIDESHOW_MS = {ms};
    const SHOW_INFO_AT_START = {info};

    const CONTROLS_HIDE_MS = {hide_ms};

{texts}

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

    function getZoomLabels() {{
        return [{labels}];
    }}

    // [Breite, Hoehe, Spalten, Zeilen, Rand x, Rand y, Kachel-IDs]
    function getZoomLevel(img, lvl) {{
        var k = img * 100 + lvl;
{zoom_fn}
        return null;
    }}
}}
""".format(ms=ms, info="true" if settings["info_beim_start"] else "false",
           hide_ms=int(round(settings["touch_ausblenden_sekunden"] * 1000)),
           screen=screen[0], tile=screen[0] // 2, ids=ids, names=names, widths=widths,
           heights=heights, labels=labels, zoom_fn=zoom_fn, texts=texts)
    PHOTO_DATA_MC.write_text(src, encoding="utf-8")


def compose_view(Image, entry, zoom_index, vx, vy, screen, cache=None):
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
    """Same as GalleryView.placeView()."""
    if size <= S:
        return int((size - S) / 2)
    v = max(0, int(target))
    v = ((v + t // 2) // t) * t
    return min(v, size - S)


def self_test_tiles(PIL, entries, settings, pipe_palette, screen):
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
            full = Image.new("RGB", (pw, ph), (0, 0, 0))
            num = int(e["id"][5:])
            for j in range(z["rows"]):
                for i in range(z["cols"]):
                    k = j * z["cols"] + i
                    with Image.open(str(RES_PHOTOS_DIR / "z{:02d}_{}_{:02d}.png".format(
                            num, zi + 1, k))) as ti:
                        x0, y0, x1, y1 = tile_rect(i, j, t, ox, oy, wz, hz)
                        if ti.size != (x1 - x0, y1 - y0):
                            raise BuildError("Internal error: tile {} has the wrong size.".format(k))
                        full.paste(ti.convert("RGB"), (x0 + ox, y0 + oy))
            def positions(size, step):
                if size <= S:
                    return [place_view(0, size, S, t)]
                pos = list(range(0, size - S + 1, step))
                if pos[-1] != size - S:
                    pos.append(size - S)
                return pos
            grid = set((vx, vy) for vy in positions(ph, t) for vx in positions(pw, t))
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
                        raise BuildError("Internal error in the zoom self-test (picture {}, level {}, "
                                         "view {},{}).".format(num, zi + 1, vx, vy))
                    checked += 1
    if max_loaded > 4 or max_free > 9:
        raise BuildError("Internal error: a view needs too many tiles ({} / {}).".format(
            max_loaded, max_free))
    return checked, max_loaded, max_free


def write_previews(PIL, entries, screen):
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
        warn("Launcher icon could not be resized ({}). Using the existing icon.".format(e))


# Developer Key
def ensure_developer_key(settings):
    if settings["developer_key_pfad"]:
        p = Path(settings["developer_key_pfad"])
        if not p.is_file():
            raise BuildError("The configured developer key was not found:\n  {}\n"
                             "Please check 'developer_key_pfad' in einstellungen.ini or leave it empty."
                             .format(p), "key")
        return p, False
    if DEFAULT_KEY.is_file() and DEFAULT_KEY.stat().st_size > 0:
        return DEFAULT_KEY, False
    KEY_DIR.mkdir(exist_ok=True)
    info("No developer key yet - creating one (only once) ...")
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
        warn("Creating the key with Python failed ({}).".format(e))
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
        "No developer key could be created.\n"
        "Fix A: connect to the internet and start again (the package 'cryptography' is\n"
        "       then installed automatically).\n"
        "Fix B: run 'Monkey C: Generate a Developer Key' in Visual Studio Code and enter\n"
        "       the path of the .der file as 'developer_key_pfad' in einstellungen.ini.", "key")


# Compile
ERROR_HINTS = [
    (r"(invalid|unknown|not a valid|no such).{0,40}device|device.{0,40}(not found|not installed|invalid)",
     "hint_device", "The device profile is missing in the SDK. Download the device in the SDK Manager under 'Devices'."),
    (r"private key|developer key|signing key|unable to sign|keyspec|invalid key",
     "hint_key", "Problem with the developer key. Rename the folder 'developer_key' and start again - a new key is created."),
    (r"undefined symbol|cannot find symbol|could not find symbol|not available|not supported|"
     r"api level|minapilevel",
     "hint_api", "A Garmin function is not available for this device/SDK. Please update the SDK in the SDK Manager."),
    (r"outofmemory|java heap|could not reserve|could not create the java virtual machine",
     "hint_memory", "Java does not have enough memory. Close other programs and try again."),
    (r"(java|javaw).{0,30}(not recognized|nicht erkannt|not found|nicht gefunden)|"
     r"no java runtime|unable to locate a java",
     "hint_java", "Java was not found. Please install Java."),
    (r"\.png|bitmap|image",
     "hint_image", "Problem with a picture file. Please check or replace the picture."),
]


def compile_app(monkeyc, key, jungle=JUNGLE, out=PRG_FILE):
    BIN_DIR.mkdir(exist_ok=True)
    if out.exists():
        out.unlink()
    cmd = [str(monkeyc), "-d", DEVICE_ID, "-f", str(jungle), "-o", str(out),
           "-y", str(key), "-r", "-w"]
    info("Compiler: {}".format(monkeyc))
    try:
        result = subprocess.run(cmd, cwd=str(jungle.parent), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, universal_newlines=True,
                                encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        raise BuildError("The compiler could not be started ({}).\n"
                         "Is the SDK fully installed and Java available?".format(e), "compiler_start")
    output = result.stdout or ""
    lines = [l for l in output.splitlines() if l.strip()]
    for l in lines[-40:]:
        say("    | " + l)
    if result.returncode != 0 or not out.is_file() or out.stat().st_size == 0:
        hints, keys = [], []
        err_lines = [l for l in lines if re.search(r"error|fehler|exception", l, re.I)]
        low = "\n".join(err_lines or lines).lower()
        for pattern, key, hint in ERROR_HINTS:
            if re.search(pattern, low) and key not in keys:
                keys.append(key)
                hints.append(hint)
        msg = "Compiling failed (exit code {}).\n".format(result.returncode)
        if hints:
            msg += "Probable cause:\n- " + "\n- ".join(hints)
        else:
            msg += "The exact message is in the lines starting with '|' above."
        raise BuildError(msg, "compile", hints=keys)


# Main
def kb(n):
    return "{:,.0f} KB".format(n / 1024.0).replace(",", "'")


def update_manifest(device_id, manifest=MANIFEST):
    try:
        text = manifest.read_text(encoding="utf-8")
    except OSError:
        raise BuildError("manifest.xml is missing or not readable. Please reinstall the program.", "damaged")
    new, n = re.subn(r'<iq:product id="[^"]*"\s*/>', '<iq:product id="{}"/>'.format(device_id), text)
    if n != 1:
        raise BuildError("manifest.xml was changed and does not contain exactly one device.\n"
                         "Please restore the original manifest.xml.", "damaged")
    if new != text:
        manifest.write_text(new, encoding="utf-8")


# Watch face
def face_palette(mode, palette):
    if mode == "grau":
        return [0x000000, 0x555555, 0xAAAAAA, 0xFFFFFF]
    if mode == "sw":
        return [0x000000, 0xFFFFFF]
    return palette


def face_picture(PIL, rgb, size, settings, palette):
    ImageOps = PIL[1]
    w, h = rgb.size
    s = min(w, h)
    square = rgb.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    mode = settings["zb_farbe"]
    st = dict(settings)
    if mode != "farbe":
        square = ImageOps.autocontrast(square.convert("L"), cutoff=1).convert("RGB")
        st.update(farbsaettigung=1.0, dithering=True,
                  kontrast=settings["kontrast"] * (1.3 if mode == "sw" else 1.05))
    return Pipeline(PIL, st, face_palette(mode, palette)).render(square, (size, size))


def face_files(files):
    try:
        keys = json.loads(FACE_SEL_FILE.read_text(encoding="utf-8")) if FACE_SEL_FILE.is_file() else []
    except (OSError, ValueError):
        keys = []
    keys = set(k for k in keys if isinstance(k, str))
    chosen = [f for f in files if crop_key(f) in keys]
    return (chosen or files[:1])[:FACE_MAX]


def build_face(PIL, files, settings, screen, palette):
    Image, ImageOps = PIL[0], PIL[1]
    size = screen[0]
    FACE_RES_DIR.mkdir(parents=True, exist_ok=True)
    for old in FACE_RES_DIR.iterdir():
        if old.is_file() and (re.fullmatch(r"face\d+\.png", old.name) or old.name == "photos.xml"):
            old.unlink()
    ids = []
    for path in face_files(files):
        im, err = load_image(Image, ImageOps, path)
        if err:
            warn("'{}' is skipped for the watch face: {}".format(path.name, err))
            continue
        pic = face_picture(PIL, to_rgb(Image, im), size, settings, palette)
        num = len(ids) + 1
        pic.save(str(FACE_RES_DIR / "face{:02d}.png".format(num)), "PNG", optimize=True)
        ids.append("Face{:02d}".format(num))
        info("Watch face picture {}: {}".format(num, path.name))
    if not ids:
        raise BuildError("No picture could be used for the watch face.", "all_broken")
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<!-- Generated by tools/build.py -->", "<drawables>"]
    lines += ['    <bitmap id="{0}" filename="{1}.png" dithering="none" />'.format(i, i.lower()) for i in ids]
    lines.append("</drawables>")
    (FACE_RES_DIR / "photos.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    lang = settings["sprache"]
    fields = ", ".join(str(FACE_FIELDS[f]) for f in settings["zb_felder"])
    src = """// Generated by tools/build.py

import Toybox.Lang;

module FaceData {{

    const SIZE = {size};
    const INTERVAL = {interval};
    const POSITION = {pos};
    const TEXT = {text};
    const TXT_STEPS = {steps};
    const TXT_BPM = {bpm};

    function getIds() {{
        return [{ids}];
    }}

    function getFields() {{
        return [{fields}];
    }}
}}
""".format(size=size, interval=settings["zb_intervall"] * 60 if settings["zb_diashow"] else 0,
           pos={"oben": 0, "mitte": 1, "unten": 2}[settings["zb_position"]],
           text=mc_string(settings["zb_text"]), steps=mc_string(i18n.tr("w_steps", lang)),
           bpm=mc_string(i18n.tr("w_bpm", lang)), ids=", ".join("Rez.Drawables." + i for i in ids),
           fields=fields)
    FACE_DATA_MC.write_text(src, encoding="utf-8")
    if ICON_FILE.is_file():
        shutil.copyfile(str(ICON_FILE), str(FACE_ICON))
    update_manifest(DEVICE_ID, FACE_MANIFEST)
    return len(ids)


def too_big_message(est, settings):
    return ("The app would be about {} (safety limit max_app_kb: {} KB).\n"
            "The zoom tiles need a lot of space. Options:\n"
            "  - use fewer pictures\n"
            "  - drop the highest zoom level, e.g. zoom_stufen = 1.5, 2, 3\n"
            "  - use 'anpassung = kreis' (smaller base pictures)\n"
            "  - raise 'max_app_kb' (at your own risk)\n"
            "  - turn zoom off: zoom = nein".format(kb(est), settings["max_app_kb"]))


def settings_face_enabled():
    try:
        return load_settings()["zifferblatt"]
    except BuildError:
        return False


def run_simulator(settings):
    headline("Photo Gallery in the Garmin simulator ({})".format(DEVICE_NAME))
    if not PRG_FILE.is_file():
        raise BuildError("bin\\PhotoGallery.prg is missing. Please run BUILD_APP.bat first.")
    monkeyc = find_monkeyc(settings)
    if monkeyc is None:
        raise BuildError(SDK_HELP, "sdk_missing")
    bindir = monkeyc.parent
    ext = ".bat" if monkeyc.suffix.lower() == ".bat" else ""
    sim = bindir / ("connectiq" + ext)
    monkeydo = bindir / ("monkeydo" + ext)
    for f in (sim, monkeydo):
        if not f.is_file():
            raise BuildError("{} is missing in the SDK. Please reinstall the SDK in the SDK Manager.".format(f.name))
    info("Starting the simulator ...")
    try:
        subprocess.Popen([str(sim)], cwd=str(bindir))
    except OSError as e:
        raise BuildError("The simulator could not be started ({}).".format(e))
    import time
    time.sleep(8)
    info("Loading the app into the simulator ...")
    for attempt in range(3):
        r = subprocess.run([str(monkeydo), str(PRG_FILE), DEVICE_ID], cwd=str(PROJECT))
        if r.returncode == 0:
            break
        time.sleep(5)
    else:
        raise BuildError("The app could not be loaded into the simulator.\n"
                         "Tip: keep the simulator window open and start TEST_SIMULATOR.bat again.")
    info("")
    info("The app is running in the simulator. Buttons: click the buttons of the watch.")
    info("Memory: simulator menu 'File' -> 'View Memory'.")
    return 0


def main(argv=None):
    global DEVICE_ID, DEVICE_NAME
    parser = argparse.ArgumentParser(description="Photo Gallery Build")
    parser.add_argument("--nur-bilder", action="store_true",
                        help="only process pictures, do not compile")
    parser.add_argument("--simulator", action="store_true",
                        help="start the built app in the Connect IQ simulator")
    args = parser.parse_args(argv)
    if args.simulator:
        settings = load_settings()
        DEVICE_ID = settings["geraet"]
        DEVICE_NAME = DEVICES[DEVICE_ID]["name"]
        return run_simulator(settings)
    total = (6 if args.nur_bilder else 8) + (1 if settings_face_enabled() else 0)

    headline("Photo Gallery - building the app")

    step(1, total, "Reading settings")
    settings = load_settings()
    DEVICE_ID = settings["geraet"]
    DEVICE_NAME = DEVICES[DEVICE_ID]["name"]
    zoom_on = bool(settings["zoom_stufen"])
    info("Device: {} ({})".format(DEVICE_NAME, DEVICE_ID))
    info("Fit: {}, max. pictures: {}, dithering: {}, slideshow: {} s".format(
        settings["anpassung"], settings["max_bilder"], "ja" if settings["dithering"] else "nein",
        settings["diashow_sekunden"]))
    info("Zoom: {}".format(", ".join(zoom_label(z) for z in [1.0] + settings["zoom_stufen"])
                           if zoom_on else "off"))
    update_manifest(DEVICE_ID)

    step(2, total, "Checking Python packages")
    ensure_package("PIL", "Pillow")
    from PIL import Image, ImageOps, ImageEnhance, ImageFilter
    import PIL as _pil
    Image.MAX_IMAGE_PIXELS = MAX_SOURCE_PIXELS
    PIL = (Image, ImageOps, ImageEnhance, ImageFilter)
    info("Pillow {} is ready.".format(getattr(_pil, "__version__", "?")))

    step(3, total, "Finding pictures in 'photos'")
    files = find_photos(settings["max_bilder"])
    CROPS.clear()
    CROPS.update(load_crops())
    info("{} picture(s) found (alphabetical order):".format(len(files)))
    for i, f in enumerate(files, 1):
        info("  {:2d}. {}{}".format(i, f.name, "  (cropped)" if crop_key(f) in CROPS else ""))

    step(4, total, "Checking Garmin SDK and device profile '{}'".format(DEVICE_ID))
    monkeyc = None if args.nur_bilder else find_monkeyc(settings)
    device_dir = find_device_dir()
    prof = read_device_profile(device_dir)
    if not args.nur_bilder:
        if monkeyc is None:
            raise BuildError(SDK_HELP, "sdk_missing")
        info("SDK compiler: {}".format(monkeyc))
        if device_dir is None:
            raise BuildError(
                "The device profile '{0}' is not installed.\n"
                "Fix: start the SDK Manager -> 'Devices' -> search for '{1}' ->\n"
                "download exactly this model, then start again."
                .format(DEVICE_ID, DEVICE_NAME.replace("Fenix", "fenix")),
                "device_missing", device=DEVICE_NAME.replace("Fenix", "fenix"))
        if not (shutil.which("java") or os.environ.get("JAVA_HOME")):
            warn("Java was not found. The Garmin compiler needs Java.\n"
                 "If compiling fails: please install Java.")
    if device_dir is not None:
        info("Device profile: {} (read: {})".format(device_dir, ", ".join(prof["files"]) or "-"))
    screen = prof["screen"] or DEVICES[DEVICE_ID]["screen"]
    if screen[0] != screen[1] or screen[0] % 2:
        raise BuildError("Unexpected display size {}x{} - this project only supports round\n"
                         "displays with an even pixel count (Fenix 7 / 7X).".format(*screen))
    palette = prof["palette"] or default_palette()
    icon_size = prof["icon"] or FALLBACK_ICON
    info("Display: {} x {} pixels {}".format(screen[0], screen[1],
         "(from SDK)" if prof["screen"] else "(default, profile not read)"))
    info("Palette: {} colors {}".format(len(palette),
         "(from SDK)" if prof["palette"] else "(default 64-color palette)"))
    if prof["memory"]:
        info("Memory limit for watch apps (SDK): {}".format(kb(prof["memory"])))
    else:
        info("Memory limit for watch apps: not found in the device profile"
             + (" (no SDK)." if device_dir is None else "."))
    tile = screen[0] // 2
    peak_zoom = (screen[0] * screen[1] * 9) // 4

    factor = 1.0
    entries = None
    for round_no in range(MAX_SHRINK_ROUNDS + 1):
        step(5, total, "Optimizing pictures" + ("" if factor == 1.0 else
                                                " (scaled to {:.0%})".format(factor)))
        if zoom_on:
            info("Creating zoom tiles from the original photos - this takes a moment ...")
        entries, broken = process_images(PIL, files, settings, screen, palette, factor)
        for name, err in broken:
            warn("'{}' is skipped: {}".format(name, err))
        if not entries:
            raise BuildError("None of the pictures could be processed (all damaged or invalid).",
                             "all_broken")
        base_total = sum(e["est_bytes"] for e in entries)
        zoom_total = sum(e["zoom_bytes"] for e in entries)
        est_total = base_total + zoom_total
        biggest = max(max(e["est_bytes"] for e in entries), peak_zoom if zoom_on else 0)
        for i, e in enumerate(entries, 1):
            ztxt = ""
            if e["zooms"]:
                ztxt = "  zoom: {} tiles".format(sum(len(z["tiles"]) for z in e["zooms"]))
                if any(z["upscaled"] for z in e["zooms"]):
                    ztxt += " (original too small for high zoom levels)"
            info("{:2d}. {:<20} {:>5}x{:<5} -> {:>3}x{:<3}{}".format(
                i, e["src"].name[:20], e["orig"][0], e["orig"][1], e["size"][0], e["size"][1], ztxt))
        info("Estimated size: pictures {}, zoom tiles {}, total {}".format(
            kb(base_total), kb(zoom_total), kb(est_total)))
        info("Peak picture memory on the watch: about {} (dragging, 9 tiles);".format(kb(biggest)))
        if zoom_on:
            info("normal view and buttons: about {}.".format(kb(screen[0] * screen[1])))

        need_shrink = False
        if prof["memory"] and biggest > prof["memory"] * 0.5:
            warn("A picture or zoom view uses more than half of the app memory (SDK).")
            need_shrink = True
        if est_total > settings["max_app_kb"] * 1024 * 0.9:
            if zoom_on:
                raise BuildError(too_big_message(est_total, settings), "too_big",
                                 size=kb(est_total), limit=settings["max_app_kb"])
            warn("The pictures together are larger than the safety limit max_app_kb.")
            need_shrink = True
        if need_shrink and round_no < MAX_SHRINK_ROUNDS and factor > MIN_SCALE_FACTOR:
            factor = max(MIN_SCALE_FACTOR, factor * 0.85)
            continue

        write_resources(entries)
        write_photo_data(entries, settings, screen)
        make_icon(PIL, icon_size)
        if zoom_on:
            checked, max_tiles, max_free = self_test_tiles(PIL, entries, settings, palette, screen)
            info("Zoom self-test passed: {} views checked pixel by pixel, max. {} tiles\n"
                 "at once (buttons) and {} tiles (dragging).".format(
                     checked, max_tiles, max_free))
        write_previews(PIL, entries, screen)
        n_res = len(entries) + sum(len(z["tiles"]) for e in entries for z in e["zooms"])
        info("Resources created: resources\\photos\\ ({} pictures, {} image files)".format(
            len(entries), n_res))
        info("Preview created:   vorschau\\00_uebersicht.png" +
             (", vorschau\\00_zoom_uebersicht.png" if zoom_on else ""))

        if args.nur_bilder:
            if settings["zifferblatt"]:
                step(6, total, "Watch face pictures")
                build_face(PIL, files, settings, screen, palette)
            step(total, total, "Done (pictures only, not compiled)")
            return 0

        step(6, total, "Checking developer key")
        key, created = ensure_developer_key(settings)
        info(("New developer key created: {}" if created else "Developer key: {}").format(key))

        step(7, total, "Compiling the app (with many zoom tiles this can take several minutes)")
        compile_app(monkeyc, key)
        size = PRG_FILE.stat().st_size

        step(8, total, "Checking app size")
        info("PhotoGallery.prg: {} (safety limit: {} KB)".format(kb(size), settings["max_app_kb"]))
        if size <= settings["max_app_kb"] * 1024:
            break
        if zoom_on:
            PRG_FILE.unlink()
            raise BuildError(too_big_message(size, settings), "too_big",
                             size=kb(size), limit=settings["max_app_kb"])
        if round_no >= MAX_SHRINK_ROUNDS or factor <= MIN_SCALE_FACTOR:
            PRG_FILE.unlink()
            raise BuildError(
                "The app is {} and larger than the safety limit of {} KB,\n"
                "even though the pictures were already scaled down.\n"
                "Fix: use fewer pictures, set 'anpassung = kreis' or raise 'max_app_kb'."
                .format(kb(size), settings["max_app_kb"]), "too_big",
                size=kb(size), limit=settings["max_app_kb"])
        new_factor = max(MIN_SCALE_FACTOR,
                         factor * min(0.9, math.sqrt(settings["max_app_kb"] * 1024.0 / size) * 0.95))
        warn("App too large - scaling the pictures down and compiling again.")
        factor = new_factor

    if settings["zifferblatt"]:
        step(total, total, "Building the watch face")
        n_face = build_face(PIL, files, settings, screen, palette)
        compile_app(monkeyc, key, FACE_JUNGLE, FACE_PRG)
        info("PhotoFace.prg: {} ({} picture(s))".format(kb(FACE_PRG.stat().st_size), n_face))
    elif FACE_PRG.is_file():
        FACE_PRG.unlink()

    headline("DONE - the app was built successfully")
    info("File:    {}".format(PRG_FILE))
    info("Device:  {}".format(DEVICE_NAME))
    info("Size:    {}   Pictures: {}".format(kb(PRG_FILE.stat().st_size), len(entries)))
    info("")
    info("Next step: connect the watch via USB and start INSTALL_APP.bat (or use the Foto-Uploader).")
    return 0


def run(argv=None):
    try:
        code = main(argv)
    except BuildError as e:
        headline("ERROR")
        for line in str(e).splitlines():
            say("  " + line)
        say("@@error " + json.dumps({"key": e.key or "generic", "kw": e.kw}))
        code = 1
    except KeyboardInterrupt:
        say("\nCancelled.")
        code = 1
    except Exception as e:
        import traceback
        headline("UNEXPECTED ERROR")
        say("  " + "{}: {}".format(type(e).__name__, e))
        say("  Technical details:")
        for line in traceback.format_exc().splitlines():
            say("    " + line)
        code = 1
    return code


if __name__ == "__main__":
    sys.exit(run())
