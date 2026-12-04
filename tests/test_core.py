import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import i18n  # noqa: E402
from PIL import Image, ImageEnhance, ImageFilter, ImageOps  # noqa: E402

PIL = (Image, ImageOps, ImageEnhance, ImageFilter)


class Translations(unittest.TestCase):
    def test_server_texts_complete(self):
        for key, entry in i18n.T.items():
            self.assertEqual(set(entry), set(i18n.LANGS), key)

    def test_ui_texts_complete(self):
        html = (ROOT / "tools" / "uploader.html").read_text(encoding="utf-8")
        block = html[html.index("const I18N = {"):html.index("const LANGS")]
        keys = {}
        for lang in i18n.LANGS:
            start = block.index("  {}: {{".format(lang))
            end = block.index("\n  }", start)
            keys[lang] = set(re.findall(r'(?:^|[\s{,])(\w+): "', block[start:end]))
        for lang in i18n.LANGS:
            self.assertEqual(keys[lang], keys["en"], lang)
        used = set(re.findall(r'''(?:\bt\(|data-i18n(?:-html|-title|-alt)?=)["']([a-z_0-9]+)["']''', html))
        used.discard("fld_")
        self.assertFalse(used - keys["en"], "undefined UI keys")

    def test_resolve(self):
        self.assertEqual(i18n.resolve("de"), "de")
        self.assertIn(i18n.resolve("xx"), i18n.LANGS)
        self.assertEqual(i18n.tr("w_steps", "fr"), "pas")


class Crop(unittest.TestCase):
    def test_valid_crop(self):
        self.assertIsNone(build.valid_crop({"x": 0, "y": 0, "w": 1, "h": 1}))
        self.assertIsNone(build.valid_crop({"x": 0.5, "y": 0.5, "w": 0.001, "h": 0.5}))
        self.assertIsNone(build.valid_crop("nope"))
        c = build.valid_crop({"x": 0.9, "y": -1, "w": 0.5, "h": 2})
        self.assertAlmostEqual(c["x"], 0.9)
        self.assertAlmostEqual(c["w"], 0.1)
        self.assertEqual((c["y"], c["h"]), (0.0, 1.0))

    def test_apply_crop(self):
        im = Image.new("RGB", (1000, 500))
        out = build.apply_crop(im, {"x": 0.25, "y": 0.0, "w": 0.5, "h": 1.0})
        self.assertEqual(out.size, (500, 500))

    def test_names(self):
        self.assertEqual(build.crop_key("03_Mountain_Lake.jpg"), "Mountain_Lake.jpg")
        self.assertEqual(build.safe_display_name(Path("12_Misty_Forest.jpg")), "Misty Forest")
        self.assertEqual(build.zoom_label(1.5, "en"), "1.5x")
        self.assertEqual(build.zoom_label(1.5, "de"), "1,5x")


class Settings(unittest.TestCase):
    def load(self, extra=""):
        with tempfile.TemporaryDirectory() as d:
            ini = Path(d) / "einstellungen.ini"
            ini.write_text((ROOT / "einstellungen.ini").read_text(encoding="utf-8") + extra, encoding="utf-8")
            old = build.SETTINGS_FILE
            build.SETTINGS_FILE = ini
            try:
                return build.load_settings()
            finally:
                build.SETTINGS_FILE = old

    def test_defaults(self):
        s = self.load()
        self.assertEqual(s["geraet"], "fenix7x")
        self.assertEqual(s["zoom_stufen"], [1.5, 2.0, 3.0, 4.0])
        self.assertFalse(s["zifferblatt"])

    def test_face_settings(self):
        s = self.load("\nzifferblatt = ja\nzb_farbe = sw\nzb_modus = diashow\nzb_intervall = 30\n"
                      "zb_felder = datum, zeit, datum\nzb_text = 100% Berg\n")
        self.assertTrue(s["zifferblatt"])
        self.assertTrue(s["zb_diashow"])
        self.assertEqual(s["zb_felder"], ["datum", "zeit"])
        self.assertEqual(s["zb_text"], "100% Berg")

    def test_invalid(self):
        with self.assertRaises(build.BuildError):
            self.load("\nzb_farbe = rot\n")
        with self.assertRaises(build.BuildError):
            self.load("\nzb_felder = zeit, wetter\n")


class WatchFace(unittest.TestCase):
    def colors(self, mode):
        settings = dict(build.load_settings(), zb_farbe=mode)
        src = Image.open(ROOT / "samples" / "01_Alpenglow.jpg").convert("RGB")
        pic = build.face_picture(PIL, src, 280, settings, build.default_palette())
        self.assertEqual(pic.size, (280, 280))
        return {c for _, c in pic.getcolors(1000)}

    def test_gray(self):
        self.assertLessEqual(self.colors("grau"), {(0, 0, 0), (85, 85, 85), (170, 170, 170), (255, 255, 255)})

    def test_black_white(self):
        self.assertEqual(self.colors("sw"), {(0, 0, 0), (255, 255, 255)})


class EndToEnd(unittest.TestCase):
    def test_process_pictures(self):
        with tempfile.TemporaryDirectory() as d:
            proj = Path(d)
            for name in ("source", "resources", "face"):
                shutil.copytree(ROOT / name, proj / name,
                                ignore=shutil.ignore_patterns("photos", "PhotoData.mc", "FaceData.mc"))
            for name in ("manifest.xml", "monkey.jungle"):
                shutil.copy(ROOT / name, proj / name)
            (proj / "tools").mkdir()
            shutil.copy(ROOT / "tools" / "icon_master.png", proj / "tools")
            ini = (ROOT / "einstellungen.ini").read_text(encoding="utf-8")
            ini = ini.replace("zoom_stufen = 1.5, 2, 3, 4", "zoom_stufen = 1.5, 2")
            (proj / "einstellungen.ini").write_text(ini + "\nzifferblatt = ja\nzb_farbe = grau\n", encoding="utf-8")
            (proj / "photos").mkdir()
            for f in sorted((ROOT / "samples").glob("*.jpg"))[:3]:
                shutil.copy(f, proj / "photos")
            env = dict(os.environ, PG_PROJECT=str(proj), PYTHONIOENCODING="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "build.py"), "--nur-bilder"],
                               env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("Zoom self-test passed", r.stdout)
            self.assertTrue((proj / "resources" / "photos" / "photos.xml").is_file())
            self.assertTrue((proj / "face" / "resources" / "photos" / "face01.png").is_file())
            data = (proj / "source" / "PhotoData.mc").read_text(encoding="utf-8")
            self.assertIn("TXT_NO_PHOTOS", data)
            self.assertIn("FaceData", (proj / "face" / "source" / "FaceData.mc").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
