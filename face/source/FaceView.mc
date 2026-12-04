import Toybox.Activity;
import Toybox.ActivityMonitor;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.Time;
import Toybox.Time.Gregorian;
import Toybox.WatchUi;

class FaceView extends WatchUi.WatchFace {

    private var _ids;
    private var _bitmap = null;
    private var _shown = -1;

    function initialize() {
        WatchFace.initialize();
        _ids = FaceData.getIds();
    }

    function onLayout(dc) {
    }

    function onUpdate(dc) {
        var w = dc.getWidth();
        var h = dc.getHeight();
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
        dc.clear();

        var n = _ids.size();
        if (n > 0) {
            var idx = 0;
            if (FaceData.INTERVAL > 0 && n > 1) {
                idx = (Time.now().value() / FaceData.INTERVAL) % n;
            }
            if (idx != _shown || _bitmap == null) {
                _bitmap = null;
                _bitmap = WatchUi.loadResource(_ids[idx]);
                _shown = idx;
            }
            dc.drawBitmap((w - FaceData.SIZE) / 2, (h - FaceData.SIZE) / 2, _bitmap);
        }
        drawFields(dc, w, h);
    }

    function onEnterSleep() {
        WatchUi.requestUpdate();
    }

    function onExitSleep() {
        WatchUi.requestUpdate();
    }

    // Fields
    private function drawFields(dc, w, h) {
        var fields = FaceData.getFields();
        var texts = [];
        var fonts = [];
        for (var i = 0; i < fields.size(); i++) {
            var text = fieldText(fields[i]);
            if (text != null) {
                texts.add(text);
                fonts.add(fields[i] == 1 ? Graphics.FONT_NUMBER_HOT : Graphics.FONT_SMALL);
            }
        }
        var total = 0;
        for (var i = 0; i < fonts.size(); i++) {
            total += dc.getFontHeight(fonts[i]);
        }
        var y = (h - total) / 2;
        if (FaceData.POSITION == 0) {
            y = (h * 16) / 100;
        } else if (FaceData.POSITION == 2) {
            y = (h * 86) / 100 - total;
        }
        for (var i = 0; i < texts.size(); i++) {
            var fh = dc.getFontHeight(fonts[i]);
            drawOutlined(dc, w / 2, y + fh / 2, fonts[i], texts[i]);
            y += fh;
        }
    }

    private function fieldText(field) {
        if (field == 1) {
            var ct = System.getClockTime();
            var hour = ct.hour;
            if (!System.getDeviceSettings().is24Hour) {
                hour = hour % 12;
                if (hour == 0) {
                    hour = 12;
                }
            }
            return Lang.format("$1$:$2$", [hour, ct.min.format("%02d")]);
        }
        if (field == 2) {
            var info = Gregorian.info(Time.now(), Time.FORMAT_MEDIUM);
            return Lang.format("$1$ $2$ $3$", [info.day_of_week, info.day, info.month]);
        }
        if (field == 3) {
            var battery = System.getSystemStats().battery;
            return (battery + 0.5).toNumber().toString() + "%";
        }
        if (field == 4) {
            var am = ActivityMonitor.getInfo();
            if (am != null && am.steps != null) {
                return am.steps.toString() + " " + FaceData.TXT_STEPS;
            }
            return null;
        }
        if (field == 5) {
            var ai = Activity.getActivityInfo();
            if (ai != null && ai.currentHeartRate != null) {
                return ai.currentHeartRate.toString() + " " + FaceData.TXT_BPM;
            }
            return "-- " + FaceData.TXT_BPM;
        }
        if (field == 6) {
            return FaceData.TEXT;
        }
        return null;
    }

    private function drawOutlined(dc, x, y, font, text) {
        var just = Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER;
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_TRANSPARENT);
        for (var dx = -2; dx <= 2; dx += 2) {
            for (var dy = -2; dy <= 2; dy += 2) {
                if (dx != 0 || dy != 0) {
                    dc.drawText(x + dx, y + dy, font, text, just);
                }
            }
        }
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(x, y, font, text, just);
    }
}
