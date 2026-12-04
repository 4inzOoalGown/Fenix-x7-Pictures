// Galerie-Ansicht mit Zoom, Tasten- und Touch-Bedienung.
//
// Speicherkonzept:
//  - Normale Ansicht: immer hoechstens EIN Bild geladen (_bitmap).
//  - Zoom (1,5x - 4x): Die Zoomstufen werden NICHT auf der Uhr berechnet,
//    sondern vom Build-Skript aus dem Originalfoto erzeugt (dadurch scharf)
//    und in Kacheln mit halber Displaygroesse zerlegt.
//      * Tasten / Schaltflaechen: Ausschnitt liegt auf dem Kachelraster
//        -> hoechstens 2 x 2 = 4 Kacheln geladen (ca. 1 Vollbild).
//      * Ziehen mit dem Finger: Ausschnitt folgt dem Finger pixelgenau
//        -> hoechstens 3 x 3 = 9 Kacheln geladen (ca. 2,25 Vollbilder).
//        Der naechste Tastendruck richtet den Ausschnitt wieder am Raster aus.
//    Noch sichtbare Kacheln werden weiterverwendet, nur neue geladen.
//  - Vor jedem Laden werden nicht mehr benoetigte Bilder/Kacheln freigegeben.
//  - Verwendet nur WatchUi.loadResource() und Dc.drawBitmap() - kein
//    Skalieren auf der Uhr, keine Animationen, keine Vibration.

import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Timer;
import Toybox.WatchUi;

// Unter-Modi im Zoom-Modus (START schaltet weiter)
module GalleryMode {
    const SUB_ZOOM = 0;    // UP = vergroessern, DOWN = verkleinern
    const SUB_PAN_V = 1;   // UP = nach oben,    DOWN = nach unten
    const SUB_PAN_H = 2;   // UP = nach links,   DOWN = nach rechts
}

class GalleryView extends WatchUi.View {

    private var _ids;
    private var _names;
    private var _widths;
    private var _heights;
    private var _count = 0;

    private var _labels;
    private var _zoomCount = 1;
    private var _screen = 0;
    private var _tile = 0;

    private var _index = 0;
    private var _loadedIndex = -1;
    private var _bitmap = null;

    private var _showInfo = false;
    private var _slideshow = false;
    private var _timer = null;

    // Zoom-Zustand
    private var _zoomMode = false;
    private var _zoomLevel = 0;          // 0 = 1x
    private var _sub = 0;
    private var _lvl = null;             // [Breite, Hoehe, Spalten, Zeilen, Rand x, Rand y, Kachel-IDs]
    private var _vx = 0;                 // linke obere Ecke des sichtbaren Ausschnitts
    private var _vy = 0;
    private var _ox = 0;                 // Rand links/oben im Kachelraster
    private var _oy = 0;
    private var _pw = 0;                 // Groesse des Kachelrasters
    private var _ph = 0;
    private var _tileKeys = null;        // geladene Kacheln (Index im Raster)
    private var _tileBmps = null;

    // Touch-Zustand
    private var _controls = false;       // Schaltflaechen + / - sichtbar
    private var _hideTimer = null;       // blendet die Schaltflaechen aus
    private var _dragActive = false;
    private var _dragMoved = false;      // Ausschnitt wurde per Ziehen verschoben
    private var _lastX = 0;
    private var _lastY = 0;

    function initialize() {
        View.initialize();
        _ids = PhotoData.getIds();
        _names = PhotoData.getNames();
        _widths = PhotoData.getWidths();
        _heights = PhotoData.getHeights();
        _count = _ids.size();
        _labels = PhotoData.getZoomLabels();
        _zoomCount = _labels.size();
        _screen = PhotoData.SCREEN;
        _tile = PhotoData.TILE;
        _showInfo = PhotoData.SHOW_INFO_AT_START;
    }

    function onLayout(dc) {
    }

    function onShow() {
        if (_slideshow) {
            startTimer();
        }
    }

    // Ansicht verdeckt (z. B. Menue) oder geschlossen: Timer anhalten,
    // alle geladenen Bilder freigeben. Sie werden bei Bedarf neu geladen.
    function onHide() {
        stopTimer();
        stopHideTimer();
        _controls = false;
        _dragActive = false;
        freeAll();
    }

    function onUpdate(dc) {
        var sw = dc.getWidth();
        var sh = dc.getHeight();

        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
        dc.clear();

        if (_count == 0) {
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
            dc.drawText(sw / 2, sh / 2, Graphics.FONT_SMALL, "Keine Bilder",
                Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
            return;
        }

        if (isZoomed()) {
            drawZoomed(dc);
        } else {
            drawBase(dc, sw, sh);
        }

        if (_controls) {
            if (!_zoomMode && _showInfo) {
                drawInfo(dc, sw, sh);
            }
            drawControls(dc);
        } else if (_zoomMode) {
            drawZoomLabel(dc, sw, sh);
        } else if (_showInfo) {
            drawInfo(dc, sw, sh);
        }
    }

    // ------------------------------------------------------------ Zeichnen

    private function drawBase(dc, sw, sh) {
        if (_loadedIndex != _index || _bitmap == null) {
            _bitmap = null;   // altes Bild zuerst freigeben
            _bitmap = WatchUi.loadResource(_ids[_index]);
            _loadedIndex = _index;
        }
        dc.drawBitmap((sw - _widths[_index]) / 2, (sh - _heights[_index]) / 2, _bitmap);
    }

    private function drawZoomed(dc) {
        var t = _tile;
        var cols = _lvl[2];
        var rows = _lvl[3];
        var ids = _lvl[6];

        // Sichtbare Kacheln bestimmen (2 x 2 auf dem Raster, 3 x 3 beim Ziehen)
        var i0 = 0;
        if (_vx > 0) {
            i0 = _vx / t;
        }
        var i1 = (_vx + _screen - 1) / t;
        if (i1 > cols - 1) {
            i1 = cols - 1;
        }
        var j0 = 0;
        if (_vy > 0) {
            j0 = _vy / t;
        }
        var j1 = (_vy + _screen - 1) / t;
        if (j1 > rows - 1) {
            j1 = rows - 1;
        }

        var n = (i1 - i0 + 1) * (j1 - j0 + 1);
        var keys = new [n];
        var xs = new [n];
        var ys = new [n];
        var bmps = new [n];
        var k = 0;
        for (var j = j0; j <= j1; j++) {
            for (var i = i0; i <= i1; i++) {
                keys[k] = j * cols + i;
                var x = i * t;
                if (x < _ox) {
                    x = _ox;
                }
                var y = j * t;
                if (y < _oy) {
                    y = _oy;
                }
                xs[k] = x - _vx;
                ys[k] = y - _vy;
                k++;
            }
        }

        // Noch sichtbare Kacheln weiterverwenden
        if (_tileKeys != null) {
            for (var a = 0; a < n; a++) {
                for (var b = 0; b < _tileKeys.size(); b++) {
                    if (_tileKeys[b] == keys[a]) {
                        bmps[a] = _tileBmps[b];
                    }
                }
            }
        }
        // Nicht mehr sichtbare Kacheln freigeben, BEVOR neue geladen werden
        _tileKeys = null;
        _tileBmps = null;

        for (var c = 0; c < n; c++) {
            if (bmps[c] == null) {
                bmps[c] = WatchUi.loadResource(ids[keys[c]]);
            }
        }
        _tileKeys = keys;
        _tileBmps = bmps;

        for (var d = 0; d < n; d++) {
            dc.drawBitmap(xs[d], ys[d], bmps[d]);
        }
    }

    private function drawZoomLabel(dc, sw, sh) {
        var text = _labels[_zoomLevel];
        if (_sub == GalleryMode.SUB_PAN_V) {
            text = text + "  Hoch/Runter";
        } else if (_sub == GalleryMode.SUB_PAN_H) {
            text = text + "  Links/Rechts";
        } else {
            text = text + "  Zoom +/-";
        }
        drawLabel(dc, sw / 2, (sh * 88) / 100, text, Graphics.FONT_XTINY);
    }

    // Bildname oben, Bildnummer (z. B. 3/15) unten.
    private function drawInfo(dc, sw, sh) {
        var font = Graphics.FONT_XTINY;
        var counter = Lang.format("$1$/$2$", [_index + 1, _count]);
        if (_slideshow) {
            counter = counter + "  Auto";
        }
        drawLabel(dc, sw / 2, (sh * 12) / 100, _names[_index], font);
        drawLabel(dc, sw / 2, (sh * 88) / 100, counter, font);
    }

    // Text mit schwarzem, abgerundetem Hintergrund, damit er auf jedem Bild lesbar ist.
    private function drawLabel(dc, cx, cy, text, font) {
        var tw = dc.getTextWidthInPixels(text, font);
        var th = dc.getFontHeight(font);
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_TRANSPARENT);
        dc.fillRoundedRectangle(cx - tw / 2 - 6, cy - th / 2 - 1, tw + 12, th + 2, 6);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, cy, font, text,
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // Touch-Schaltflaechen: "-" links unten, "+" rechts unten, Zoomstufe dazwischen.
    private function drawControls(dc) {
        var y = buttonY();
        var r = buttonRadius();
        var level = 0;
        if (_zoomMode) {
            level = _zoomLevel;
        }
        drawRoundButton(dc, minusX(), y, r, false, _zoomMode && _zoomLevel > 0);
        drawRoundButton(dc, plusX(), y, r, true, _zoomCount > 1 && level < _zoomCount - 1);
        drawLabel(dc, _screen / 2, y, _labels[level], Graphics.FONT_XTINY);
    }

    private function drawRoundButton(dc, cx, cy, r, plus, enabled) {
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(cx, cy, r);
        if (enabled) {
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        } else {
            dc.setColor(Graphics.COLOR_DK_GRAY, Graphics.COLOR_TRANSPARENT);
        }
        dc.drawCircle(cx, cy, r);
        dc.drawCircle(cx, cy, r - 1);
        // Symbole aus Rechtecken (unabhaengig von der Schrift)
        var a = r / 2;
        dc.fillRectangle(cx - a, cy - 2, 2 * a, 4);
        if (plus) {
            dc.fillRectangle(cx - 2, cy - a, 4, 2 * a);
        }
    }

    // Lage der Schaltflaechen (innerhalb des runden Displays)
    private function buttonY() {
        return (_screen * 80) / 100;
    }

    private function buttonRadius() {
        return (_screen * 9) / 100;
    }

    private function minusX() {
        return _screen / 2 - _screen / 4;
    }

    private function plusX() {
        return _screen / 2 + _screen / 4;
    }

    // Trefferflaeche etwas groesser als die gezeichnete Schaltflaeche
    private function hitButton(x, y, cx) {
        var r = buttonRadius() + 12;
        var dx = x - cx;
        var dy = y - buttonY();
        return dx * dx + dy * dy <= r * r;
    }

    // ------------------------------------------------------- Tasten

    function isZoomMode() {
        return _zoomMode;
    }

    function isInfoOn() {
        return _showInfo;
    }

    function isSlideshowOn() {
        return _slideshow;
    }

    // START
    function select() {
        if (_count == 0) {
            return;
        }
        hideControls();
        if (!_zoomMode) {
            if (_zoomCount > 1) {
                _zoomMode = true;
                _zoomLevel = 0;
                _sub = GalleryMode.SUB_ZOOM;
            } else {
                // Zoom beim Build ausgeschaltet: START zeigt dann die Bildinfo.
                _showInfo = !_showInfo;
            }
            WatchUi.requestUpdate();
            return;
        }
        // Im Zoom-Modus: Zoom -> Hoch/Runter -> Links/Rechts -> Zoom ...
        // (Richtungen, in die nicht verschoben werden kann, werden uebersprungen.)
        var next = _sub;
        for (var tries = 0; tries < 3; tries++) {
            next = (next + 1) % 3;
            if (next == GalleryMode.SUB_ZOOM
                || (next == GalleryMode.SUB_PAN_V && canPanY())
                || (next == GalleryMode.SUB_PAN_H && canPanX())) {
                break;
            }
        }
        _sub = next;
        WatchUi.requestUpdate();
    }

    // UP (dir = -1) bzw. DOWN (dir = +1)
    function upDown(dir) {
        hideControls();
        if (!_zoomMode) {
            navigate(dir);
        } else if (_sub == GalleryMode.SUB_PAN_V) {
            pan(0, dir);
        } else if (_sub == GalleryMode.SUB_PAN_H) {
            pan(dir, 0);
        } else {
            setZoomLevel(_zoomLevel - dir);   // UP = groesser, DOWN = kleiner
        }
        WatchUi.requestUpdate();
    }

    // BACK im Zoom-Modus
    function exitZoom() {
        hideControls();
        resetZoom();
        WatchUi.requestUpdate();
    }

    // ------------------------------------------------------- Touch

    // Antippen: Schaltflaechen + / - bedienen bzw. ein-/ausblenden.
    function touchTap(x, y) {
        if (_count == 0) {
            return;
        }
        if (_controls) {
            if (hitButton(x, y, minusX())) {
                touchZoom(-1);
            } else if (hitButton(x, y, plusX())) {
                touchZoom(1);
            } else {
                hideControls();
                WatchUi.requestUpdate();
            }
            return;
        }
        showControls();
    }

    private function touchZoom(dir) {
        if (!_zoomMode) {
            if (dir < 0 || _zoomCount <= 1) {
                showControls();
                return;
            }
            _zoomMode = true;
            _zoomLevel = 0;
            _sub = GalleryMode.SUB_ZOOM;
        }
        setZoomLevel(_zoomLevel + dir);
        if (_zoomLevel == 0) {
            resetZoom();   // 1x per Touch = normale Ansicht (Wischen wechselt Bilder)
        }
        showControls();    // Ausblende-Zeit neu starten
    }

    // Wischen: im Bild ohne Zoom wechselt es das Bild, im vergroesserten
    // Bild verschiebt es den Ausschnitt (Ersatz, falls kein Ziehen gemeldet wird).
    function touchSwipe(direction) {
        if (_count == 0) {
            return;
        }
        if (isZoomed()) {
            if (_dragMoved) {
                _dragMoved = false;   // Geste wurde bereits per Ziehen ausgefuehrt
                return;
            }
            if (direction == WatchUi.SWIPE_LEFT) {
                pan(1, 0);
            } else if (direction == WatchUi.SWIPE_RIGHT) {
                pan(-1, 0);
            } else if (direction == WatchUi.SWIPE_UP) {
                pan(0, 1);
            } else if (direction == WatchUi.SWIPE_DOWN) {
                pan(0, -1);
            }
            WatchUi.requestUpdate();
            return;
        }
        if (direction == WatchUi.SWIPE_LEFT || direction == WatchUi.SWIPE_UP) {
            navigate(1);    // Finger nach links: naechstes Bild
        } else {
            navigate(-1);   // Finger nach rechts: vorheriges Bild
        }
    }

    // Ziehen: verschiebt den Ausschnitt im vergroesserten Bild.
    // type: 0 = Start, 1 = Bewegung, 2 = Ende (WatchUi.DRAG_TYPE_*).
    // Rueckgabe true = Ereignis verarbeitet.
    function touchDrag(type, x, y) {
        if (type == WatchUi.DRAG_TYPE_START) {
            _dragActive = true;
            _dragMoved = false;
            _lastX = x;
            _lastY = y;
            return isZoomed();
        }
        if (!_dragActive) {
            return false;
        }
        if (type == WatchUi.DRAG_TYPE_STOP) {
            _dragActive = false;
        }
        if (!isZoomed()) {
            return false;
        }
        var dx = x - _lastX;
        var dy = y - _lastY;
        // Kleinste Bewegungen sammeln, das spart Neuzeichnen
        if (dx * dx + dy * dy < 9 && type != WatchUi.DRAG_TYPE_STOP) {
            return true;
        }
        _lastX = x;
        _lastY = y;
        var moved = false;
        if (canPanX()) {
            var nx = clampView(_vx - dx, _pw);
            if (nx != _vx) {
                _vx = nx;
                moved = true;
            }
        }
        if (canPanY()) {
            var ny = clampView(_vy - dy, _ph);
            if (ny != _vy) {
                _vy = ny;
                moved = true;
            }
        }
        if (moved) {
            _dragMoved = true;
            WatchUi.requestUpdate();
        }
        return true;
    }

    private function showControls() {
        _controls = true;
        stopHideTimer();
        if (PhotoData.CONTROLS_HIDE_MS > 0) {
            if (_hideTimer == null) {
                _hideTimer = new Timer.Timer();
            }
            _hideTimer.start(method(:onHideControlsTimer), PhotoData.CONTROLS_HIDE_MS, false);
        }
        WatchUi.requestUpdate();
    }

    private function hideControls() {
        _controls = false;
        stopHideTimer();
    }

    private function stopHideTimer() {
        if (_hideTimer != null) {
            _hideTimer.stop();
        }
    }

    // Timer-Callback: Schaltflaechen automatisch ausblenden.
    function onHideControlsTimer() {
        _controls = false;
        WatchUi.requestUpdate();
    }

    // ------------------------------------------------------- Bildwechsel

    // step = +1 (naechstes Bild) oder -1 (vorheriges Bild).
    // Nach dem letzten Bild geht es wieder mit dem ersten weiter und umgekehrt.
    function navigate(step) {
        if (_count == 0) {
            return;
        }
        resetZoom();
        _index = (_index + step + _count) % _count;
        if (_slideshow) {
            startTimer();   // volle Anzeigedauer fuer das neue Bild
        }
        WatchUi.requestUpdate();
    }

    function toggleInfo() {
        _showInfo = !_showInfo;
        WatchUi.requestUpdate();
    }

    function toggleSlideshow() {
        _slideshow = !_slideshow;
        if (_slideshow) {
            startTimer();
        } else {
            stopTimer();
        }
        WatchUi.requestUpdate();
    }

    // Timer-Callback der Diashow. Im Zoom-Modus pausiert die Diashow.
    function onSlideshowTimer() {
        if (_count == 0 || _zoomMode) {
            return;
        }
        _index = (_index + 1) % _count;
        WatchUi.requestUpdate();
    }

    // ------------------------------------------------------- Zoom intern

    private function isZoomed() {
        return _zoomMode && _zoomLevel > 0 && _lvl != null;
    }

    private function resetZoom() {
        _zoomMode = false;
        _zoomLevel = 0;
        _sub = GalleryMode.SUB_ZOOM;
        _lvl = null;
        _tileKeys = null;
        _tileBmps = null;
        _dragActive = false;
        _dragMoved = false;
    }

    private function freeAll() {
        _bitmap = null;
        _loadedIndex = -1;
        _tileKeys = null;
        _tileBmps = null;
    }

    private function canPanX() {
        return _zoomLevel > 0 && _lvl != null && _pw > _screen;
    }

    private function canPanY() {
        return _zoomLevel > 0 && _lvl != null && _ph > _screen;
    }

    private function setZoomLevel(newLevel) {
        if (newLevel < 0) {
            newLevel = 0;
        }
        if (newLevel > _zoomCount - 1) {
            newLevel = _zoomCount - 1;
        }
        if (newLevel == _zoomLevel) {
            return;
        }

        // Bildmitte merken (0.0 - 1.0), damit der Ausschnitt beim Zoomen bleibt
        var cx = 0.5;
        var cy = 0.5;
        if (_zoomLevel > 0 && _lvl != null) {
            cx = (_vx + _screen / 2 - _ox).toFloat() / _lvl[0];
            cy = (_vy + _screen / 2 - _oy).toFloat() / _lvl[1];
        }

        _tileKeys = null;
        _tileBmps = null;
        _lvl = null;
        _zoomLevel = newLevel;

        if (newLevel == 0) {
            _sub = GalleryMode.SUB_ZOOM;
            WatchUi.requestUpdate();
            return;
        }

        // Normales Bild wird im Zoom nicht gebraucht: freigeben
        _bitmap = null;
        _loadedIndex = -1;

        _lvl = PhotoData.getZoomLevel(_index, newLevel);
        if (_lvl == null) {
            _zoomLevel = 0;
            WatchUi.requestUpdate();
            return;
        }
        _pw = _lvl[2] * _tile;
        _ph = _lvl[3] * _tile;
        _ox = _lvl[4];   // Rand vor dem Bild; die Bildmitte liegt auf einer Rasterlinie
        _oy = _lvl[5];
        _vx = placeView(cx * _lvl[0] + _ox - _screen / 2, _pw);
        _vy = placeView(cy * _lvl[1] + _oy - _screen / 2, _ph);

        if ((_sub == GalleryMode.SUB_PAN_H && !canPanX())
            || (_sub == GalleryMode.SUB_PAN_V && !canPanY())) {
            _sub = GalleryMode.SUB_ZOOM;
        }
        WatchUi.requestUpdate();
    }

    // Ausschnitt auf das Kachelraster ausrichten und begrenzen.
    private function placeView(target, size) {
        if (size <= _screen) {
            return (size - _screen) / 2;   // passt ganz: zentrieren
        }
        var maxV = size - _screen;
        var v = target.toNumber();
        if (v < 0) {
            v = 0;
        }
        v = ((v + _tile / 2) / _tile) * _tile;
        if (v > maxV) {
            v = maxV;
        }
        return v;
    }

    // Verschieben um eine halbe Displaybreite (Tasten / Wischen). Nach dem
    // Ziehen mit dem Finger wird dabei wieder auf das Kachelraster ausgerichtet.
    private function pan(dx, dy) {
        if (dx != 0 && canPanX()) {
            _vx = clampView(stepOnGrid(_vx, dx), _pw);
        }
        if (dy != 0 && canPanY()) {
            _vy = clampView(stepOnGrid(_vy, dy), _ph);
        }
        WatchUi.requestUpdate();
    }

    // Naechste Rasterlinie in Richtung dir (v ist hier immer >= 0)
    private function stepOnGrid(v, dir) {
        if (dir > 0) {
            return (v / _tile + 1) * _tile;
        }
        return ((v + _tile - 1) / _tile - 1) * _tile;
    }

    private function clampView(v, size) {
        if (v < 0) {
            return 0;
        }
        if (v > size - _screen) {
            return size - _screen;
        }
        return v;
    }

    // ------------------------------------------------------- Diashow-Timer

    private function startTimer() {
        if (_timer == null) {
            _timer = new Timer.Timer();
        } else {
            _timer.stop();
        }
        _timer.start(method(:onSlideshowTimer), PhotoData.SLIDESHOW_MS, true);
    }

    private function stopTimer() {
        if (_timer != null) {
            _timer.stop();
        }
    }
}
