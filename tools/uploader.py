#!/usr/bin/env python3
"""Foto-Uploader for Photo Gallery (Garmin Fenix 7 / 7X)."""

import sys

if sys.version_info < (3, 8):
    print("ERROR: Python 3.8 or newer is required.")
    sys.exit(1)

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
except Exception:
    pass

FROZEN = bool(getattr(sys, "frozen", False))
if FROZEN:
    PROJECT = Path(sys.executable).resolve().parent
    TOOLS = PROJECT / "tools"
else:
    TOOLS = Path(__file__).resolve().parent
    PROJECT = TOOLS.parent
os.environ["PG_PROJECT"] = str(PROJECT)
PHOTOS_DIR = PROJECT / "photos"
PREVIEW_DIR = PROJECT / "vorschau"
STATE_DIR = PROJECT / ".uploader"
THUMB_DIR = STATE_DIR / "thumbs"
WATCH_DIR = STATE_DIR / "uhr"
SAMPLES_DIR = PROJECT / "samples"
ARCHIVE_DIR = PROJECT / "archive"
ARCHIVE_CROPS = ARCHIVE_DIR / ".zuschnitt.json"
LAST_BUILD = STATE_DIR / "letzter_build.json"
SETTINGS_FILE = PROJECT / "einstellungen.ini"
JRE_DIR = PROJECT / "jre"
PORTABLE_CIQ = PROJECT / "ConnectIQ"
PRG_FILE = PROJECT / "bin" / "PhotoGallery.prg"
BUILD_PY = TOOLS / "build.py"
INSTALL_PS1 = TOOLS / "install_app.ps1"
HTML_FILE = TOOLS / "uploader.html"

DEFAULT_PORT = 8765
OPEN_URLS = ("https://developer.garmin.com/connect-iq/sdk/",
             "https://github.com/giudicea/fenix-x7-pictures",
             "https://github.com/giudicea/fenix-x7-pictures/discussions")
MAX_UPLOAD = 200 * 1024 * 1024
DIRECT_EXT = (".png", ".jpg", ".jpeg")
CONVERT_EXT = (".webp", ".bmp", ".gif", ".tif", ".tiff", ".heic", ".heif")
THUMB_SIZE = 320
IS_WINDOWS = os.name == "nt"
TEST_WATCH_DIR = os.environ.get("PG_TEST_WATCH_DIR", "").strip()

EDITABLE = {
    "geraet": r"^(fenix7x|fenix7)$",
    "zoom": r"^(ja|nein)$",
    "zoom_stufen": r"^[0-9.,; x]{1,40}$",
    "anpassung": r"^(kreis|mittel|voll)$",
    "max_bilder": r"^[0-9]{1,2}$",
    "diashow_sekunden": r"^[0-9]{1,3}$",
    "info_beim_start": r"^(ja|nein)$",
    "sprache": r"^(|en|de|es|fr)$",
    "zifferblatt": r"^(ja|nein)$",
    "zb_farbe": r"^(farbe|grau|sw)$",
    "zb_modus": r"^(fest|diashow)$",
    "zb_intervall": r"^[0-9]{1,4}$",
    "zb_felder": r"^[a-z, ]{0,80}$",
    "zb_text": r"^[^;#%\r\n\"]{0,30}$",
    "zb_position": r"^(oben|mitte|unten)$",
}


import build  # noqa: E402
import i18n  # noqa: E402
from i18n import tr as _tr  # noqa: E402


def lang():
    try:
        return i18n.resolve(read_settings_raw().get("sprache", ""))
    except Exception:
        return i18n.system_lang()


def tr(key, **kw):
    return _tr(key, lang(), **kw)

if (PORTABLE_CIQ / "Sdks").is_dir() and not os.environ.get("PG_CIQ_HOME"):
    os.environ["PG_CIQ_HOME"] = str(PORTABLE_CIQ)

if (JRE_DIR / "bin" / ("java.exe" if os.name == "nt" else "java")).is_file():
    os.environ["JAVA_HOME"] = str(JRE_DIR)
    os.environ["PATH"] = str(JRE_DIR / "bin") + os.pathsep + os.environ.get("PATH", "")


def log(text):
    print("  " + text, flush=True)


# Photos
_photos_lock = threading.RLock()
PREFIX_RE = re.compile(r"^\d{1,3}_")


def list_photos():
    if not PHOTOS_DIR.is_dir():
        return []
    files = []
    for p in PHOTOS_DIR.iterdir():
        if p.is_file() and p.suffix.lower() in DIRECT_EXT and not p.name.startswith("."):
            files.append(p)
    files.sort(key=lambda p: build.natural_key(p.name))
    return files


def base_name(name):
    return PREFIX_RE.sub("", name, count=1)


def clean_filename(name):
    name = Path(name.replace("\\", "/")).name
    stem, ext = os.path.splitext(name)
    out = []
    for ch in stem:
        if ch.isalnum() or ch in " -_.()":
            out.append(ch)
        else:
            out.append("_")
    stem = re.sub(r"\s+", " ", "".join(out)).strip(" .") or "Bild"
    return stem[:60], ext.lower()


def unique_target(name):
    target = PHOTOS_DIR / name
    stem, ext = os.path.splitext(name)
    n = 2
    while target.exists():
        target = PHOTOS_DIR / "{}_{}{}".format(stem, n, ext)
        n += 1
    return target


def renumber(order_names):
    with _photos_lock:
        current = list_photos()
        by_name = {p.name: p for p in current}
        ordered = [by_name[n] for n in order_names if n in by_name]
        seen = {p.name for p in ordered}
        ordered += [p for p in current if p.name not in seen]
        width = 2 if len(ordered) < 100 else 3
        plan = []
        for i, p in enumerate(ordered, 1):
            new = "{:0{w}d}_{}".format(i, base_name(p.name), w=width)
            plan.append((p, new))
        if all(p.name == new for p, new in plan):
            return
        temps = []
        for i, (p, new) in enumerate(plan):
            tmp = PHOTOS_DIR / ".umbenennen_{:03d}{}".format(i, p.suffix.lower())
            p.rename(tmp)
            temps.append((tmp, new))
        for tmp, new in temps:
            target = PHOTOS_DIR / new
            if target.exists():
                stem, ext = os.path.splitext(new)
                target = unique_target(stem + "_x" + ext)
            tmp.rename(target)


def save_upload(filename, data):
    stem, ext = clean_filename(filename)
    if ext not in DIRECT_EXT + CONVERT_EXT:
        raise ValueError(tr("unsupported_image", name=filename))
    if not data:
        raise ValueError(tr("empty_file", name=filename))
    with _photos_lock:
        PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
        renumber([p.name for p in list_photos()])
        count = len(list_photos())
        width = 2 if count + 1 < 100 else 3
        prefix = "{:0{w}d}_".format(count + 1, w=width)
        taken = {base_name(p.name).lower() for p in list_photos()}
        n, base = 2, stem
        while (base + (ext if ext in DIRECT_EXT else ".jpg")).lower() in taken:
            base = "{}_{}".format(stem, n)
            n += 1
        stem = base
        if ext in DIRECT_EXT:
            target = unique_target(prefix + stem + ext)
            image_check(data, filename)
            target.write_bytes(data)
        else:
            target = unique_target(prefix + stem + ".jpg")
            convert_to_jpg(data, ext, filename, target)
        renumber([p.name for p in list_photos()])
        return target.name


def _pil():
    build.ensure_package("PIL", "Pillow")
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = build.MAX_SOURCE_PIXELS
    return Image, ImageOps


def image_check(data, filename):
    Image, _ = _pil()
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.verify()
    except Exception:
        raise ValueError(tr("broken_image", name=filename))


def convert_to_jpg(data, ext, filename, target):
    Image, ImageOps = _pil()
    if ext in (".heic", ".heif"):
        try:
            heif = build.ensure_package("pillow_heif", "pillow-heif")
            heif.register_heif_opener()
        except Exception:
            raise ValueError(tr("heic_missing"))
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (0, 0, 0))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        im.save(str(target), "JPEG", quality=95)
    except ValueError:
        raise
    except Exception:
        raise ValueError(tr("broken_image", name=filename))


def thumbnail(name, folder=PHOTOS_DIR):
    p = folder / name
    if p.parent != folder or not p.is_file():
        return None
    st = p.stat()
    key = hashlib.sha1("{}|{}|{}".format(base_name(name), st.st_size, st.st_mtime_ns)
                       .encode("utf-8")).hexdigest()[:16]
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    t = THUMB_DIR / (key + ".jpg")
    if not t.is_file():
        Image, ImageOps = _pil()
        try:
            with Image.open(str(p)) as im:
                im.draft("RGB", (THUMB_SIZE * 2, THUMB_SIZE * 2))
                im = ImageOps.exif_transpose(im)
                im = im.convert("RGB")
                im.thumbnail((THUMB_SIZE, THUMB_SIZE))
                im.save(str(t), "JPEG", quality=82)
        except Exception:
            return None
    return t.read_bytes()


_crop_lock = threading.Lock()


def load_crops():
    if not build.CROP_FILE.is_file():
        return {}
    try:
        data = json.loads(build.CROP_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_crops(crops):
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    if crops:
        build.CROP_FILE.write_text(json.dumps(crops, indent=1, sort_keys=True), encoding="utf-8")
    elif build.CROP_FILE.is_file():
        build.CROP_FILE.unlink()


def get_crop(name):
    return build.valid_crop(load_crops().get(build.crop_key(name)))


def set_crop(name, crop):
    if not (PHOTOS_DIR / name).is_file():
        raise ValueError(tr("photo_not_found"))
    with _crop_lock:
        crops = load_crops()
        c = build.valid_crop(crop) if crop else None
        if c:
            crops[build.crop_key(name)] = {k: round(v, 5) for k, v in c.items()}
        else:
            crops.pop(build.crop_key(name), None)
        save_crops(crops)


def forget_crops(names):
    with _crop_lock:
        crops = load_crops()
        for n in names:
            crops.pop(build.crop_key(n), None)
        save_crops(crops)


def parse_crop(text):
    if not text:
        return None
    try:
        x, y, w, h = (float(v) for v in text.split(","))
    except ValueError:
        return None
    return build.valid_crop({"x": x, "y": y, "w": w, "h": h})


def oriented_image(name, max_side=None):
    Image, ImageOps = _pil()
    p = PHOTOS_DIR / name
    if p.parent != PHOTOS_DIR or not p.is_file():
        return None
    im = Image.open(str(p))
    if max_side:
        im.draft("RGB", (max_side, max_side))
    im.load()
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    return im


def editor_image(name, max_side=1400):
    p = PHOTOS_DIR / name
    if p.parent != PHOTOS_DIR or not p.is_file():
        return None
    st = p.stat()
    key = hashlib.sha1("e|{}|{}|{}|{}".format(base_name(name), st.st_size, st.st_mtime_ns, max_side)
                       .encode("utf-8")).hexdigest()[:16]
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    f = THUMB_DIR / (key + ".jpg")
    if not f.is_file():
        Image, _ = _pil()
        im = oriented_image(name, max_side)
        if im is None:
            return None
        im = build.to_rgb(Image, im)
        im.thumbnail((max_side, max_side), Image.LANCZOS)
        im.save(str(f), "JPEG", quality=88)
    return f.read_bytes()


class WatchRenderer:
    def __init__(self):
        self.lock = threading.Lock()
        self.cache_key = None
        self.cache_img = None
        self.profiles = {}

    def context(self):
        settings = build.load_settings()
        dev = settings["geraet"]
        if dev not in self.profiles:
            build.DEVICE_ID = dev
            self.profiles[dev] = build.read_device_profile(build.find_device_dir())
        prof = self.profiles[dev]
        screen = prof["screen"] or build.DEVICES[dev]["screen"]
        palette = prof["palette"] or build.default_palette()
        return settings, screen, palette

    def source(self, name):
        p = PHOTOS_DIR / name
        st = p.stat()
        key = (name, st.st_size, st.st_mtime_ns)
        if key != self.cache_key:
            Image, _ = _pil()
            im = oriented_image(name)
            self.cache_img = build.to_rgb(Image, im)
            self.cache_key = key
        return self.cache_img

    def render(self, name, crop, scale=2):
        p = PHOTOS_DIR / name
        if p.parent != PHOTOS_DIR or not p.is_file():
            return None
        settings, screen, palette = self.context()
        st = p.stat()
        sig = json.dumps([base_name(name), st.st_size, st.st_mtime_ns, crop, scale, screen,
                          [settings[k] for k in ("anpassung", "hochskalieren", "dithering",
                                                 "farbsaettigung", "kontrast", "schaerfen")]],
                         sort_keys=True)
        key = hashlib.sha1(sig.encode("utf-8")).hexdigest()[:20]
        WATCH_DIR.mkdir(parents=True, exist_ok=True)
        f = WATCH_DIR / (key + ".png")
        if f.is_file():
            return f.read_bytes()
        from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
        with self.lock:
            rgb = self.source(name)
            if crop:
                rgb = build.apply_crop(rgb, crop)
            tw, th = build.target_size(rgb.width, rgb.height, screen, settings["anpassung"],
                                       settings["hochskalieren"], 1.0)
            pipe = build.Pipeline((Image, ImageOps, ImageEnhance, ImageFilter), settings, palette)
            q = pipe.render(rgb, (tw, th))
        sw, sh = screen
        canvas = Image.new("RGB", (sw, sh), (0, 0, 0))
        canvas.paste(q, ((sw - tw) // 2, (sh - th) // 2))
        canvas = canvas.resize((sw * scale, sh * scale), Image.NEAREST)
        mask = Image.new("L", canvas.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, canvas.width - 1, canvas.height - 1), fill=255)
        out = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        out.paste(canvas, (0, 0), mask)
        buf = io.BytesIO()
        out.save(buf, "PNG", optimize=False)
        data = buf.getvalue()
        f.write_bytes(data)
        return data


renderer = WatchRenderer()


# Portable copy of the Garmin SDK
def portable_ready():
    return (PORTABLE_CIQ / "Sdks").is_dir() and (PORTABLE_CIQ / "Devices").is_dir()


class PortableCopy(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.state = {"state": "copying", "done": 0, "total": 0, "error": None}

    def sources(self):
        saved = os.environ.pop("PG_CIQ_HOME", None)
        try:
            settings = build.load_settings()
            monkeyc = build.find_monkeyc(settings)
            homes = [h for h in build.ciq_homes() if h.resolve() != PORTABLE_CIQ.resolve()]
        finally:
            if saved:
                os.environ["PG_CIQ_HOME"] = saved
        if monkeyc is None or PORTABLE_CIQ.resolve() in monkeyc.resolve().parents:
            raise ValueError(tr("port_no_sdk"))
        sdk = monkeyc.parent.parent
        pairs = [(sdk, PORTABLE_CIQ / "Sdks" / sdk.name)]
        for dev in build.DEVICES:
            for home in homes:
                d = home / "Devices" / dev
                if d.is_dir():
                    pairs.append((d, PORTABLE_CIQ / "Devices" / dev))
                    break
        return pairs

    def run(self):
        try:
            files = []
            for src, dst in self.sources():
                dst.mkdir(parents=True, exist_ok=True)
                for root, dirs, names in os.walk(str(src)):
                    dirs[:] = [d for d in dirs if d.lower() not in ("samples", "doc", "docs")]
                    for n in names:
                        f = Path(root) / n
                        files.append((f, dst / f.relative_to(src)))
            self.state["total"] = sum(f.stat().st_size for f, _ in files)
            for f, target in files:
                target.parent.mkdir(parents=True, exist_ok=True)
                if not (target.is_file() and target.stat().st_size == f.stat().st_size):
                    shutil.copy2(str(f), str(target))
                self.state["done"] += f.stat().st_size
            os.environ["PG_CIQ_HOME"] = str(PORTABLE_CIQ)
            self.state["state"] = "done"
        except ValueError as e:
            self.state.update(state="error", error=str(e))
        except Exception as e:
            self.state.update(state="error", error=tr("port_failed", err="{}: {}".format(type(e).__name__, e)))


_portable = None


def portable_status():
    s = dict(_portable.state) if _portable else {"state": "idle", "done": 0, "total": 0, "error": None}
    s["ready"] = portable_ready()
    s["active"] = os.environ.get("PG_CIQ_HOME", "") == str(PORTABLE_CIQ)
    return s


def load_samples():
    files = sorted(p for p in SAMPLES_DIR.glob("*") if p.suffix.lower() in DIRECT_EXT) \
        if SAMPLES_DIR.is_dir() else []
    if not files:
        raise ValueError(tr("samples_missing"))
    for p in files:
        save_upload(base_name(p.name), p.read_bytes())
    return len(files)


# Watch face
def face_keys():
    try:
        data = json.loads(build.FACE_SEL_FILE.read_text(encoding="utf-8"))
        return [k for k in data if isinstance(k, str)] if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def set_face(name, on):
    if not (PHOTOS_DIR / name).is_file():
        raise ValueError(tr("photo_not_found"))
    key = build.crop_key(name)
    keys = [k for k in face_keys() if k != key]
    if on:
        keys.append(key)
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    build.FACE_SEL_FILE.write_text(json.dumps(keys), encoding="utf-8")


def forget_face(names):
    drop = {build.crop_key(n) for n in names}
    keys = face_keys()
    if any(k in drop for k in keys):
        build.FACE_SEL_FILE.write_text(json.dumps([k for k in keys if k not in drop]), encoding="utf-8")


FACE_SAMPLE = {
    "en": ("Thu 4 Dec", "steps"), "de": ("Do 4 Dez", "Schritte"),
    "es": ("jue 4 dic", "pasos"), "fr": ("jeu 4 déc", "pas"),
}


def _font(size):
    from PIL import ImageFont
    for name in ("arialbd.ttf", "segoeuib.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def render_face(scale=2):
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
    settings, screen, palette = renderer.context()
    files = list_photos()
    S = screen[0]
    canvas = Image.new("RGB", (S, S), (0, 0, 0))
    if files:
        build.CROPS.clear()
        build.CROPS.update(build.load_crops())
        f = build.face_files(files)[0]
        im, err = build.load_image(Image, ImageOps, f)
        if im is not None:
            canvas = build.face_picture((Image, ImageOps, ImageEnhance, ImageFilter),
                                        build.to_rgb(Image, im), S, settings, palette)
    lang = settings["sprache"]
    date, steps = FACE_SAMPLE.get(lang, FACE_SAMPLE["en"])
    values = {"zeit": "10:08", "datum": date, "akku": "87%", "schritte": "6543 " + steps,
              "puls": "62 " + i18n.tr("w_bpm", lang), "text": settings["zb_text"]}
    rows = [(values[k], k == "zeit") for k in settings["zb_felder"] if values.get(k)]
    big, small = int(S * 0.24), int(S * 0.085)
    hb, hs = int(S * 0.27), int(S * 0.11)
    total = sum(hb if b else hs for _, b in rows)
    y = {"oben": S * 16 // 100, "unten": S * 86 // 100 - total}.get(settings["zb_position"], (S - total) // 2)
    draw = ImageDraw.Draw(canvas)
    for text, is_big in rows:
        h = hb if is_big else hs
        draw.text((S // 2, y + h // 2), text, font=_font(big if is_big else small), fill=(255, 255, 255),
                  anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0))
        y += h
    canvas = canvas.resize((S * scale, S * scale), Image.NEAREST)
    mask = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, canvas.width - 1, canvas.height - 1), fill=255)
    out = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    out.paste(canvas, (0, 0), mask)
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return buf.getvalue()


# Archive
def _read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if data:
        path.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    elif path.is_file():
        path.unlink()


def archive_files():
    if not ARCHIVE_DIR.is_dir():
        return []
    files = [p for p in ARCHIVE_DIR.iterdir()
             if p.is_file() and p.suffix.lower() in DIRECT_EXT and not p.name.startswith(".")]
    return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)


def move_to_archive(paths):
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    with _crop_lock:
        crops = load_crops()
        acrops = _read_json(ARCHIVE_CROPS)
        start = time.time()
        for i, p in enumerate(paths):
            stem, ext = os.path.splitext(base_name(p.name))
            target = ARCHIVE_DIR / (stem + ext)
            n = 2
            while target.exists():
                target = ARCHIVE_DIR / "{}_{}{}".format(stem, n, ext)
                n += 1
            shutil.move(str(p), str(target))
            os.utime(str(target), (start + i * 0.01, start + i * 0.01))
            crop = crops.pop(build.crop_key(p.name), None)
            if crop:
                acrops[target.name] = crop
        forget_face([p.name for p in paths])
        save_crops(crops)
        _write_json(ARCHIVE_CROPS, acrops)


def restore_from_archive(names):
    with _photos_lock:
        PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
        renumber([p.name for p in list_photos()])
        restored = 0
        with _crop_lock:
            crops = load_crops()
            acrops = _read_json(ARCHIVE_CROPS)
            for name in names:
                src = ARCHIVE_DIR / name
                if src.parent != ARCHIVE_DIR or not src.is_file():
                    continue
                count = len(list_photos())
                taken = {base_name(p.name).lower() for p in list_photos()}
                stem, ext = os.path.splitext(name)
                base, n = stem, 2
                while (base + ext).lower() in taken:
                    base = "{}_{}".format(stem, n)
                    n += 1
                target = unique_target("{:02d}_{}{}".format(count + 1, base, ext))
                shutil.move(str(src), str(target))
                crop = acrops.pop(name, None)
                if crop:
                    crops[build.crop_key(target.name)] = crop
                restored += 1
            save_crops(crops)
            _write_json(ARCHIVE_CROPS, acrops)
        renumber([p.name for p in list_photos()])
        return restored


def delete_from_archive(names):
    with _crop_lock:
        acrops = _read_json(ARCHIVE_CROPS)
        deleted = 0
        for name in names:
            p = ARCHIVE_DIR / name
            if p.parent == ARCHIVE_DIR and p.is_file():
                p.unlink()
                acrops.pop(name, None)
                deleted += 1
        _write_json(ARCHIVE_CROPS, acrops)
        return deleted


def image_dims(p):
    try:
        Image, _ = _pil()
        with Image.open(str(p)) as im:
            w, h = im.size
            try:
                if im.getexif().get(0x0112, 1) in (5, 6, 7, 8):
                    w, h = h, w
            except Exception:
                pass
            return [w, h]
    except Exception:
        return None


def archive_info():
    acrops = _read_json(ARCHIVE_CROPS)
    items, total = [], 0
    for p in archive_files():
        st = p.stat()
        total += st.st_size
        items.append({"name": p.name, "label": os.path.splitext(p.name)[0].replace("_", " "),
                      "size": st.st_size, "dims": image_dims(p), "v": int(st.st_mtime),
                      "crop": bool(acrops.get(p.name))})
    return {"items": items, "size": total}


def photo_info():
    files = list_photos()
    crops = {k: build.valid_crop(v) for k, v in load_crops().items()}
    faces = set(face_keys())
    out = []
    for p in files:
        st = p.stat()
        dims = None
        try:
            Image, _ = _pil()
            with Image.open(str(p)) as im:
                w, h = im.size
                try:
                    o = im.getexif().get(0x0112, 1)
                    if o in (5, 6, 7, 8):
                        w, h = h, w
                except Exception:
                    pass
                dims = [w, h]
        except Exception:
            pass
        crop = crops.get(build.crop_key(p.name))
        if crop and dims:
            dims = [max(1, round(dims[0] * crop["w"])), max(1, round(dims[1] * crop["h"]))]
        out.append({"name": p.name, "label": os.path.splitext(base_name(p.name))[0].replace("_", " "),
                    "size": st.st_size, "dims": dims, "v": int(st.st_mtime),
                    "crop": crop, "face": build.crop_key(p.name) in faces})
    return out


def read_settings_raw():
    raw = dict(build.DEFAULTS)
    if SETTINGS_FILE.is_file():
        section = None
        for line in SETTINGS_FILE.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            s = line.strip()
            m = re.match(r"^\[(.+)\]$", s)
            if m:
                section = m.group(1).strip().lower()
                continue
            if section != "galerie" or not s or s[0] in ";#":
                continue
            m = re.match(r"^([A-Za-z_]+)\s*=\s*(.*?)\s*(?:[;#].*)?$", s)
            if m and m.group(1).lower() in raw:
                raw[m.group(1).lower()] = m.group(2)
    return {k: raw[k] for k in EDITABLE}


def write_settings(changes):
    clean = {}
    for k, v in changes.items():
        if k not in EDITABLE:
            raise ValueError(tr("unknown_setting", name=k))
        v = str(v).strip()
        if not re.match(EDITABLE[k], v):
            raise ValueError(tr("invalid_value", name=k, value=v))
        clean[k] = v
    text = SETTINGS_FILE.read_bytes().decode("utf-8-sig") if SETTINGS_FILE.is_file() else "[galerie]\r\n"
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    section, done, last_galerie = None, set(), None
    for i, line in enumerate(lines):
        s = line.strip()
        m = re.match(r"^\[(.+)\]$", s)
        if m:
            section = m.group(1).strip().lower()
            if section == "galerie":
                last_galerie = i
            continue
        if section != "galerie":
            continue
        last_galerie = i
        m = re.match(r"^(\s*)([A-Za-z_]+)(\s*=\s*)", line)
        if m and m.group(2).lower() in clean and not s.startswith((";", "#")):
            key = m.group(2).lower()
            lines[i] = m.group(1) + m.group(2) + " = " + clean[key]
            done.add(key)
    missing = [k for k in clean if k not in done]
    if missing:
        if last_galerie is None:
            lines += ["", "[galerie]"]
            last_galerie = len(lines) - 1
        for k in reversed(missing):
            lines.insert(last_galerie + 1, "{} = {}".format(k, clean[k]))
    new_text = nl.join(lines) + nl
    backup = SETTINGS_FILE.read_bytes() if SETTINGS_FILE.is_file() else None
    SETTINGS_FILE.write_text(new_text, encoding="utf-8", newline="")
    try:
        build.load_settings()
    except build.BuildError as e:
        if backup is not None:
            SETTINGS_FILE.write_bytes(backup)
        raise ValueError(str(e))


def check_setup():
    items = []
    try:
        settings = build.load_settings()
        build.DEVICE_ID = settings["geraet"]
        build.DEVICE_NAME = build.DEVICES[build.DEVICE_ID]["name"]
        items.append({"id": "settings", "ok": True, "text": tr("check_settings_ok")})
    except build.BuildError as e:
        return {"ok": False, "items": [{"id": "settings", "ok": False,
                                        "text": tr("check_settings_bad"), "help": str(e)}]}
    items.append({"id": "pillow", "ok": True, "text": tr("check_pillow")})
    try:
        monkeyc = build.find_monkeyc(settings)
    except build.BuildError:
        monkeyc = None
    items.append({"id": "sdk", "ok": monkeyc is not None,
                  "text": tr("check_sdk_ok" if monkeyc else "check_sdk_missing")})
    dev = build.find_device_dir()
    items.append({"id": "device", "ok": dev is not None,
                  "text": tr("check_device_ok" if dev else "check_device_missing", device=build.DEVICE_NAME)})
    bundled = JRE_DIR.is_dir()
    java = shutil.which("java") or os.environ.get("JAVA_HOME")
    items.append({"id": "java", "ok": bool(java),
                  "text": tr("check_java_bundled" if bundled else "check_java_ok" if java else "check_java_missing"),
                  "help": None if java else tr("java_help")})
    return {"ok": all(i["ok"] for i in items), "items": items, "program": FROZEN, "lang": lang(),
            "device": build.DEVICE_ID, "device_name": build.DEVICE_NAME,
            "device_label": build.DEVICE_NAME.replace("Fenix", "fenix")}


# Watch detection
def guess_model(name):
    n = name.lower()
    if re.search(r"f.nix\s*7\s*x", n):
        return None if "pro" in n else "fenix7x"
    if re.search(r"f.nix\s*7\s*s", n) or "pro" in n:
        return None
    if re.search(r"f.nix\s*7", n):
        return "fenix7"
    return None


def detect_watch():
    """Returns {'devices': [{'name', 'kind'}], 'error': ...}."""
    if TEST_WATCH_DIR:
        d = Path(TEST_WATCH_DIR)
        if (d / "GARMIN" / "Apps").is_dir():
            return {"devices": [{"name": "fēnix 7X (test)", "kind": "test"}]}
        return {"devices": []}
    if not IS_WINDOWS:
        return {"devices": [], "error": tr("watch_windows_only")}
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
             "-File", str(INSTALL_PS1), "-Detect"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=40,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"devices": [], "error": tr("watch_search_failed", err=type(e).__name__)}
    out = r.stdout.decode("utf-8", errors="replace").strip().splitlines()
    for line in reversed(out):
        line = line.strip().lstrip("﻿")
        if line.startswith("{"):
            try:
                data = json.loads(line)
                devs = data.get("devices") or []
                if isinstance(devs, dict):
                    devs = [devs]
                return {"devices": [{"name": d.get("name", "?"), "kind": d.get("kind", "?")}
                                    for d in devs]}
            except ValueError:
                break
    return {"devices": [], "error": tr("watch_bad_answer")}


class WatchMonitor(threading.Thread):

    def __init__(self):
        super().__init__(daemon=True)
        self.lock = threading.Lock()
        self.state = {"devices": [], "checked": 0, "error": None}
        self.last_interest = time.time()
        self.paused = False
        self.wake = threading.Event()

    def interest(self):
        self.last_interest = time.time()

    def snapshot(self):
        with self.lock:
            return dict(self.state)

    def refresh_now(self):
        res = detect_watch()
        with self.lock:
            self.state = {"devices": res.get("devices", []), "checked": time.time(),
                          "error": res.get("error")}
        return self.snapshot()

    def run(self):
        while True:
            if not self.paused and time.time() - self.last_interest < 15:
                try:
                    self.refresh_now()
                except Exception as e:
                    with self.lock:
                        self.state["error"] = str(e)
            self.wake.wait(3.0)
            self.wake.clear()


monitor = WatchMonitor()


# Job: build the app and copy it to the watch
def inputs_fingerprint():
    h = hashlib.sha256()
    for p in list_photos():
        st = p.stat()
        h.update("{}|{}|{}\n".format(p.name, st.st_size, st.st_mtime_ns).encode("utf-8"))
    for p in [SETTINGS_FILE, Path(build.__file__), PROJECT / "manifest.xml", build.CROP_FILE,
              build.FACE_SEL_FILE] + sorted((PROJECT / "face" / "source").glob("*.mc")) + \
            sorted((PROJECT / "source").glob("*.mc")):
        if p.name == "PhotoData.mc":
            continue
        if p.is_file():
            h.update(p.name.encode("utf-8"))
            h.update(p.read_bytes())
    return h.hexdigest()


class Job:
    def __init__(self, install, force_build):
        self.install = install
        self.force_build = force_build
        self.lines = []
        self.phase = "start"
        self.step = 0
        self.total = 8
        self.step_text = ""
        self.message = ""
        self.started = time.time()
        self.finished = None
        self.proc = None
        self.cancel_flag = threading.Event()
        self.skipped_build = False
        self.face = False
        self.lock = threading.Lock()

    def add(self, line):
        with self.lock:
            self.lines.append(line.rstrip("\r\n"))
            if len(self.lines) > 5000:
                del self.lines[:1000]

    def to_dict(self, since=0):
        with self.lock:
            return {"phase": self.phase, "step": self.step, "total": self.total,
                    "step_text": self.step_text, "message": self.message,
                    "install": self.install, "skipped_build": self.skipped_build, "face": self.face,
                    "lines": self.lines[since:], "line_count": len(self.lines),
                    "elapsed": round((self.finished or time.time()) - self.started)}

    def run(self):
        try:
            if not self.cancel_flag.is_set():
                self._build()
            if self.install and not self.cancel_flag.is_set():
                self._wait_for_watch()
            if self.install and not self.cancel_flag.is_set():
                self._install()
            if self.cancel_flag.is_set():
                self.phase = "cancelled"
                self.message = tr("job_cancelled")
            else:
                self.phase = "done"
                self.message = tr("job_done_install" if self.install else "job_done_build")
        except JobError as e:
            self.phase = "cancelled" if self.cancel_flag.is_set() else "error"
            self.message = tr("job_cancelled") if self.cancel_flag.is_set() else str(e)
        except Exception as e:
            self.phase = "error"
            self.message = tr("job_unexpected", err="{}: {}".format(type(e).__name__, e))
        finally:
            self.finished = time.time()
            monitor.paused = False
            monitor.wake.set()

    def _run_proc(self, cmd, encoding):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        kwargs = {}
        if IS_WINDOWS:
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.proc = subprocess.Popen(cmd, cwd=str(PROJECT), stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     env=env, **kwargs)
        for raw in iter(self.proc.stdout.readline, b""):
            line = raw.decode(encoding, errors="replace")
            self.add(line)
            m = re.match(r"^\[(\d+)/(\d+)\]\s*(.*)", line.strip())
            if m and self.phase == "build":
                self.step, self.total = int(m.group(1)), int(m.group(2))
                key = "step_6_images" if self.step == 6 and self.total == 6 else "step_{}".format(self.step)
                self.step_text = tr(key) if key in i18n.T else m.group(3)
        self.proc.wait()
        rc = self.proc.returncode
        self.proc = None
        return rc

    def _build(self):
        fp = inputs_fingerprint()
        if not list_photos():
            raise JobError(tr("job_no_photos"))
        if not self.force_build and PRG_FILE.is_file() and LAST_BUILD.is_file():
            try:
                last = json.loads(LAST_BUILD.read_text(encoding="utf-8"))
                if last.get("fingerprint") == fp and last.get("prg_size") == PRG_FILE.stat().st_size:
                    self.skipped_build = True
                    self.add("Pictures and settings unchanged - using the existing app.")
                    return
            except (OSError, ValueError):
                pass
        self.phase = "build"
        self.step_text = tr("job_building")
        cmd = [sys.executable, "--build"] if FROZEN else [sys.executable, "-u", str(BUILD_PY)]
        rc = self._run_proc(cmd, "utf-8")
        if self.cancel_flag.is_set():
            raise JobError(tr("job_cancelled"))
        if rc != 0:
            raise JobError(self._error_from_log())
        STATE_DIR.mkdir(exist_ok=True)
        LAST_BUILD.write_text(json.dumps({"fingerprint": inputs_fingerprint(),
                                          "prg_size": PRG_FILE.stat().st_size,
                                          "time": time.time()}), encoding="utf-8")

    def _error_from_log(self):
        with self.lock:
            lines = list(self.lines)
        info = None
        body = []
        for i in range(len(lines) - 1, -1, -1):
            s = lines[i].strip()
            if s.startswith("@@error ") and info is None:
                try:
                    info = json.loads(s[8:])
                except ValueError:
                    info = None
            if s in ("ERROR", "UNEXPECTED ERROR"):
                body = [l.strip() for l in lines[i + 2:]
                        if l.strip() and not l.startswith("====") and not l.startswith("@@")]
                break
        key = (info or {}).get("key") or "generic"
        kw = (info or {}).get("kw") or {}
        name = "err_" + key
        msg = tr(name if name in i18n.T else "err_generic", **kw)
        if key == "compile":
            hints = [tr(h) for h in kw.get("hints", []) if h in i18n.T]
            if hints:
                msg += "\n- " + "\n- ".join(hints)
        elif key in ("generic", "settings") and body:
            msg += "\n" + "\n".join(body[:10])
        return msg + "\n" + tr("details_below")

    def _wait_for_watch(self):
        self.phase = "wait_watch"
        self.step_text = tr("job_wait_watch")
        deadline = time.time() + 15 * 60
        while not self.cancel_flag.is_set():
            st = monitor.snapshot()
            if st["devices"] and time.time() - st["checked"] < 8:
                return
            if time.time() > deadline:
                raise JobError(tr("job_watch_timeout"))
            monitor.interest()
            monitor.wake.set()
            self.cancel_flag.wait(2.0)

    def _install(self):
        self.phase = "install"
        self.step_text = tr("job_installing")
        monitor.paused = True
        files = [PRG_FILE]
        try:
            if build.load_settings()["zifferblatt"] and build.FACE_PRG.is_file():
                files.append(build.FACE_PRG)
                self.face = True
        except build.BuildError:
            pass
        for prg in files:
            if TEST_WATCH_DIR:
                dest = Path(TEST_WATCH_DIR) / "GARMIN" / "Apps" / prg.name
                self.add("  Copying {} -> {}".format(prg, dest))
                shutil.copyfile(str(prg), str(dest))
                self.add("  DONE - {} is on the watch.".format(prg.name))
                continue
            if not IS_WINDOWS:
                raise JobError(tr("job_install_windows_only"))
            rc = self._run_proc(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
                                 "Bypass", "-File", str(INSTALL_PS1), "-PrgPath", str(prg), "-Yes"],
                                "utf-8")
            if self.cancel_flag.is_set():
                raise JobError(tr("job_cancelled"))
            if rc != 0:
                with self.lock:
                    errs = [l.strip() for l in self.lines if "ERROR:" in l]
                raise JobError(tr("job_install_failed") + ("\n" + errs[-1] if errs else "") +
                               "\n" + tr("job_install_tip"))

    def cancel(self):
        self.cancel_flag.set()
        p = self.proc
        if p is not None and p.poll() is None:
            try:
                if IS_WINDOWS:
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                else:
                    p.terminate()
            except OSError:
                pass


class JobError(Exception):
    pass


_job = None
_job_lock = threading.Lock()


def start_job(install, force_build):
    global _job
    with _job_lock:
        if _job is not None and _job.finished is None:
            raise ValueError(tr("job_running"))
        _job = Job(install, force_build)
        threading.Thread(target=_job.run, daemon=True).start()
        return _job


# HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "PhotoGalleryUploader/1.0"

    def log_message(self, fmt, *args):
        pass

    def _host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        return host in ("127.0.0.1", "localhost")

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _error(self, msg, code=HTTPStatus.BAD_REQUEST):
        self._send(code, {"ok": False, "error": msg})

    def _body(self, limit=1024 * 1024):
        n = int(self.headers.get("Content-Length") or 0)
        if n > limit:
            raise ValueError(tr("file_too_big", mb=limit // (1024 * 1024)))
        data = b""
        while len(data) < n:
            chunk = self.rfile.read(min(1 << 20, n - len(data)))
            if not chunk:
                break
            data += chunk
        return data

    def _json(self):
        try:
            return json.loads(self._body().decode("utf-8") or "{}")
        except ValueError:
            raise ValueError(tr("bad_request"))

    def do_GET(self):
        if not self._host_ok():
            return self._error("Forbidden.", HTTPStatus.FORBIDDEN)
        url = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(url.query)
        path = url.path
        try:
            if path in ("/", "/index.html"):
                return self._send(200, HTML_FILE.read_bytes(), "text/html; charset=utf-8")
            if path in ("/favicon.ico", "/favicon.png"):
                icon = TOOLS / "icon_master.png"
                if icon.is_file():
                    return self._send(200, icon.read_bytes(), "image/png")
                return self._error("Not found.", HTTPStatus.NOT_FOUND)
            if path == "/api/face/preview":
                return self._send(200, render_face(2 if q.get("scale", ["2"])[0] != "1" else 1), "image/png")
            if path == "/api/archive":
                return self._send(200, archive_info())
            if path == "/api/photos":
                return self._send(200, {"photos": photo_info(), "archived": len(archive_files()),
                                        "max": int(read_settings_raw().get("max_bilder") or 15)})
            if path == "/api/thumb":
                folder = ARCHIVE_DIR if q.get("from", [""])[0] == "archive" else PHOTOS_DIR
                data = thumbnail(q.get("name", [""])[0], folder)
                if data is None:
                    return self._error("Not found.", HTTPStatus.NOT_FOUND)
                return self._send(200, data, "image/jpeg")
            if path == "/api/image":
                data = editor_image(q.get("name", [""])[0])
                if data is None:
                    return self._error("Not found.", HTTPStatus.NOT_FOUND)
                return self._send(200, data, "image/jpeg")
            if path == "/api/uhr":
                name = q.get("name", [""])[0]
                crop = parse_crop(q["crop"][0]) if "crop" in q else get_crop(name)
                scale = 1 if q.get("scale", ["2"])[0] == "1" else 2
                data = renderer.render(name, crop, scale)
                if data is None:
                    return self._error("Not found.", HTTPStatus.NOT_FOUND)
                return self._send(200, data, "image/png")
            if path == "/api/settings":
                return self._send(200, read_settings_raw())
            if path == "/api/check":
                return self._send(200, check_setup())
            if path == "/api/status":
                monitor.interest()
                st = monitor.snapshot()
                try:
                    configured = read_settings_raw().get("geraet", "fenix7x").strip().lower()
                except Exception:
                    configured = "fenix7x"
                devices = []
                for d in st["devices"]:
                    model = guess_model(d["name"])
                    devices.append(dict(d, model=model,
                                        mismatch=bool(model and model != configured),
                                        unsupported=model is None and d["kind"] == "mtp"))
                job = _job.to_dict(int(q.get("since", ["0"])[0] or 0)) if _job else None
                prg = None
                if PRG_FILE.is_file():
                    prg = {"size": PRG_FILE.stat().st_size, "time": int(PRG_FILE.stat().st_mtime)}
                return self._send(200, {"devices": devices, "checked": st["checked"] > 0,
                                        "watch_error": st["error"], "configured": configured,
                                        "job": job, "prg": prg, "portable": portable_status(),
                                        "preview": (PREVIEW_DIR / "00_uebersicht.png").is_file()})
            if path.startswith("/vorschau/"):
                name = urllib.parse.unquote(path[len("/vorschau/"):])
                p = PREVIEW_DIR / name
                if p.parent == PREVIEW_DIR and p.is_file() and p.suffix.lower() == ".png":
                    return self._send(200, p.read_bytes(), "image/png")
                return self._error("Not found.", HTTPStatus.NOT_FOUND)
            return self._error("Not found.", HTTPStatus.NOT_FOUND)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            try:
                self._error("{}: {}".format(type(e).__name__, e), HTTPStatus.INTERNAL_SERVER_ERROR)
            except Exception:
                pass

    def do_POST(self):
        if not self._host_ok():
            return self._error("Forbidden.", HTTPStatus.FORBIDDEN)
        origin = self.headers.get("Origin")
        if origin and urllib.parse.urlparse(origin).hostname not in ("127.0.0.1", "localhost"):
            return self._error("Forbidden.", HTTPStatus.FORBIDDEN)
        url = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(url.query)
        busy = _job is not None and _job.finished is None
        try:
            if url.path == "/api/upload":
                if busy and _job.phase == "build":
                    raise ValueError(tr("busy_build"))
                name = q.get("name", [""])[0]
                data = self._body(MAX_UPLOAD)
                saved = save_upload(name, data)
                return self._send(200, {"ok": True, "name": saved})
            if url.path == "/api/order":
                if busy and _job.phase == "build":
                    raise ValueError(tr("busy_build"))
                body = self._json()
                renumber([str(n) for n in body.get("order", [])])
                return self._send(200, {"ok": True})
            if url.path == "/api/delete":
                if busy and _job.phase == "build":
                    raise ValueError(tr("busy_build"))
                body = self._json()
                names = body.get("names")
                with _photos_lock:
                    current = {p.name: p for p in list_photos()}
                    targets = list(current.values()) if body.get("all") else \
                        [current[n] for n in (names or []) if n in current]
                    move_to_archive(targets)
                    renumber([p.name for p in list_photos()])
                return self._send(200, {"ok": True, "archived": len(targets)})
            if url.path in ("/api/archive/restore", "/api/archive/delete"):
                if busy and _job.phase == "build":
                    raise ValueError(tr("busy_build"))
                body = self._json()
                names = [p.name for p in reversed(archive_files())] if body.get("all") else \
                    [str(n) for n in (body.get("names") or [])]
                if url.path.endswith("restore"):
                    return self._send(200, {"ok": True, "count": restore_from_archive(names)})
                return self._send(200, {"ok": True, "count": delete_from_archive(names)})
            if url.path == "/api/crop":
                if busy and _job.phase == "build":
                    raise ValueError(tr("busy_build"))
                body = self._json()
                set_crop(str(body.get("name", "")), body.get("crop"))
                return self._send(200, {"ok": True})
            if url.path == "/api/face":
                body = self._json()
                set_face(str(body.get("name", "")), bool(body.get("on")))
                return self._send(200, {"ok": True})
            if url.path == "/api/portable":
                global _portable
                if busy:
                    raise ValueError(tr("busy_job"))
                if _portable is None or _portable.state["state"] != "copying":
                    _portable = PortableCopy()
                    _portable.start()
                return self._send(200, {"ok": True})
            if url.path == "/api/samples":
                if busy and _job.phase == "build":
                    raise ValueError(tr("busy_build"))
                return self._send(200, {"ok": True, "count": load_samples()})
            if url.path == "/api/settings":
                if busy:
                    raise ValueError(tr("busy_job"))
                write_settings(self._json())
                return self._send(200, {"ok": True, "settings": read_settings_raw()})
            if url.path == "/api/start":
                body = self._json()
                job = start_job(bool(body.get("install", True)), bool(body.get("force", False)))
                return self._send(200, {"ok": True, "job": job.to_dict()})
            if url.path == "/api/cancel":
                if _job is not None and _job.finished is None:
                    _job.cancel()
                return self._send(200, {"ok": True})
            if url.path == "/api/watch/refresh":
                if busy and _job.phase == "install":
                    return self._send(200, {"ok": True})
                monitor.interest()
                monitor.refresh_now()
                return self._send(200, {"ok": True})
            if url.path == "/api/openurl":
                target = str(self._json().get("url", ""))
                if target not in OPEN_URLS:
                    raise ValueError(tr("unknown_target"))
                webbrowser.open(target)
                return self._send(200, {"ok": True})
            if url.path == "/api/open":
                what = self._json().get("what")
                folder = {"photos": PHOTOS_DIR, "bin": PRG_FILE.parent, "archive": ARCHIVE_DIR,
                          "project": PROJECT, "vorschau": PREVIEW_DIR}.get(what)
                if folder is None:
                    raise ValueError(tr("unknown_target"))
                folder.mkdir(parents=True, exist_ok=True)
                if IS_WINDOWS:
                    os.startfile(str(folder))
                return self._send(200, {"ok": True})
            return self._error("Not found.", HTTPStatus.NOT_FOUND)
        except ValueError as e:
            return self._error(str(e))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            try:
                self._error("{}: {}".format(type(e).__name__, e), HTTPStatus.INTERNAL_SERVER_ERROR)
            except Exception:
                pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = not IS_WINDOWS
    daemon_threads = True


def already_running(port):
    """True if a Foto-Uploader is already running on the port."""
    import urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:{}/api/settings".format(port), timeout=2) as r:
            return "PhotoGalleryUploader" in (r.headers.get("Server") or "")
    except Exception:
        return False


def make_server(preferred):
    for port in [preferred] + list(range(preferred + 1, preferred + 20)):
        try:
            return Server(("127.0.0.1", port), Handler)
        except OSError:
            continue
    return Server(("127.0.0.1", 0), Handler)


def attach_std():
    if sys.stdout is not None or os.name != "nt":
        return
    try:
        import ctypes
        import msvcrt
        h = ctypes.windll.kernel32.GetStdHandle(-11)
        if h and h != -1:
            fd = msvcrt.open_osfhandle(h, 0)
            sys.stdout = sys.stderr = open(fd, "w", encoding="utf-8", errors="replace", buffering=1)
    except Exception:
        pass


def log_to_file():
    if sys.stdout is not None:
        return
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        f = open(str(STATE_DIR / "protokoll.txt"), "w", encoding="utf-8", errors="replace", buffering=1)
        sys.stdout = sys.stderr = f
    except Exception:
        pass


def find_app_browser():
    if not IS_WINDOWS:
        return None
    cands = []
    for env in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            cands.append(Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe")
            cands.append(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe")
    for c in cands:
        if c.is_file():
            return c
    return None


def open_window(url):
    exe = find_app_browser()
    if exe is None:
        webbrowser.open(url)
        return None
    profile = STATE_DIR / "fenster"
    profile.mkdir(parents=True, exist_ok=True)
    try:
        return subprocess.Popen([str(exe), "--app=" + url, "--user-data-dir=" + str(profile),
                                 "--window-size=1200,920", "--no-first-run",
                                 "--no-default-browser-check", "--disable-features=Translate"])
    except OSError:
        webbrowser.open(url)
        return None


def job_running():
    return _job is not None and _job.finished is None


def lifetime(server, window):
    if window is not None:
        started = time.time()
        window.wait()
        if time.time() - started > 8:
            while job_running():
                time.sleep(2)
            server.shutdown()
            return
    while True:
        time.sleep(5)
        if not job_running() and time.time() - monitor.last_interest > 90:
            server.shutdown()
            return


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--build":
        attach_std()
        sys.exit(build.run(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        attach_std()
        print(json.dumps(check_setup(), ensure_ascii=False, indent=1))
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "--detect":
        attach_std()
        print(json.dumps(detect_watch(), ensure_ascii=False))
        sys.exit(0)
    import argparse
    ap = argparse.ArgumentParser(description="Foto-Uploader for Photo Gallery")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--kein-browser", action="store_true", help="do not open a window")
    ap.add_argument("--fenster", action="store_true", help="open as an app window")
    args = ap.parse_args()
    app_mode = FROZEN or args.fenster
    if FROZEN:
        log_to_file()

    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    if already_running(args.port):
        url = "http://127.0.0.1:{}/".format(args.port)
        log("The Foto-Uploader is already running: " + url)
        if not args.kein_browser:
            if app_mode:
                open_window(url)
            else:
                webbrowser.open(url)
        time.sleep(2)
        return
    server = make_server(args.port)
    port = server.server_address[1]
    url = "http://127.0.0.1:{}/".format(port)
    print()
    print("  ==============================================================")
    print("   Photo Gallery - Foto-Uploader")
    print("  ==============================================================")
    print()
    log("The interface runs in the browser:  " + url)
    log("Keep this window OPEN while you use the uploader.")
    log("To quit, simply close this window.")
    print(flush=True)
    monitor.start()
    if app_mode and not args.kein_browser:
        window = open_window(url)
        threading.Thread(target=lifetime, args=(server, window), daemon=True).start()
    elif not args.kein_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if job_running():
            _job.cancel()


if __name__ == "__main__":
    main()
