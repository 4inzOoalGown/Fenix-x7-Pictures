import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.Timer;
import Toybox.WatchUi;

module GalleryMode {
    const SUB_ZOOM = 0;
    const SUB_PAN_V = 1;
    const SUB_PAN_H = 2;
    const DOUBLE_TAP_MS = 400;
    const DOUBLE_TAP_DIST = 60;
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

    // Zoom state
    private var _zoomMode = false;
    private var _zoomLevel = 0;
    private var _sub = 0;
    private var _lvl = null;
    private var _vx = 0;
    private var _vy = 0;
    private var _ox = 0;
    private var _oy = 0;
    private var _pw = 0;
    private var _ph = 0;
    private var _tileKeys = null;
    private var _tileBmps = null;

    // Touch state
    private var _controls = false;
    private var _hideTimer = null;
    private var _dragActive = false;
    private var _dragMoved = false;
    private var _lastX = 0;
    private var _lastY = 0;
    private var _lastTapTime = 0;
    private var _lastTapX = 0;
    private var _lastTapY = 0;
    private var _controlsSince = 0;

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
            dc.drawText(sw / 2, sh / 2, Graphics.FONT_SMALL, PhotoData.TXT_NO_PHOTOS,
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

    // Drawing

    private function drawBase(dc, sw, sh) {
        if (_loadedIndex != _index || _bitmap == null) {
            _bitmap = null;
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

        if (_tileKeys != null) {
            for (var a = 0; a < n; a++) {
                for (var b = 0; b < _tileKeys.size(); b++) {
                    if (_tileKeys[b] == keys[a]) {
                        bmps[a] = _tileBmps[b];
                    }
                }
            }
        }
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
            text = text + "  " + PhotoData.TXT_PAN_V;
        } else if (_sub == GalleryMode.SUB_PAN_H) {
            text = text + "  " + PhotoData.TXT_PAN_H;
        } else {
            text = text + "  " + PhotoData.TXT_ZOOM;
        }
        drawLabel(dc, sw / 2, (sh * 88) / 100, text, Graphics.FONT_XTINY);
    }

    private function drawInfo(dc, sw, sh) {
        var font = Graphics.FONT_XTINY;
        var counter = Lang.format("$1$/$2$", [_index + 1, _count]);
        if (_slideshow) {
            counter = counter + "  " + PhotoData.TXT_AUTO;
        }
        drawLabel(dc, sw / 2, (sh * 12) / 100, _names[_index], font);
        drawLabel(dc, sw / 2, (sh * 88) / 100, counter, font);
    }

    private function drawLabel(dc, cx, cy, text, font) {
        var tw = dc.getTextWidthInPixels(text, font);
        var th = dc.getFontHeight(font);
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_TRANSPARENT);
        dc.fillRoundedRectangle(cx - tw / 2 - 6, cy - th / 2 - 1, tw + 12, th + 2, 6);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, cy, font, text,
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
    }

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
        var a = r / 2;
        dc.fillRectangle(cx - a, cy - 2, 2 * a, 4);
        if (plus) {
            dc.fillRectangle(cx - 2, cy - a, 4, 2 * a);
        }
    }

    private function buttonY() {
        return (_screen * 80) / 100;
    }

    private function buttonRadius() {
        return (_screen * 11) / 100;
    }

    private function minusX() {
        return _screen / 2 - _screen / 4;
    }

    private function plusX() {
        return _screen / 2 + _screen / 4;
    }

    private function hitButton(x, y, cx) {
        var r = buttonRadius() + 16;
        var dx = x - cx;
        var dy = y - buttonY();
        return dx * dx + dy * dy <= r * r;
    }

    // Buttons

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
                setZoomLevel(1);
            } else {
                _showInfo = !_showInfo;
            }
            WatchUi.requestUpdate();
            return;
        }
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

    function upDown(dir) {
        hideControls();
        if (!_zoomMode) {
            navigate(dir);
        } else if (_sub == GalleryMode.SUB_PAN_V) {
            pan(0, dir);
        } else if (_sub == GalleryMode.SUB_PAN_H) {
            pan(dir, 0);
        } else {
            setZoomLevel(_zoomLevel - dir);
            if (_zoomLevel == 0) {
                resetZoom();
            }
        }
        WatchUi.requestUpdate();
    }

    // BACK in zoom mode
    function exitZoom() {
        hideControls();
        resetZoom();
        WatchUi.requestUpdate();
    }

    // Touch

    function touchTap(x, y) {
        if (_count == 0) {
            return;
        }
        var now = System.getTimer();
        if (_controls && now - _controlsSince > GalleryMode.DOUBLE_TAP_MS) {
            if (hitButton(x, y, minusX())) {
                _lastTapTime = 0;
                touchZoom(-1);
                return;
            }
            if (hitButton(x, y, plusX())) {
                _lastTapTime = 0;
                touchZoom(1);
                return;
            }
        }
        var dx = x - _lastTapX;
        var dy = y - _lastTapY;
        if (_lastTapTime != 0 && now - _lastTapTime < GalleryMode.DOUBLE_TAP_MS
            && dx * dx + dy * dy < GalleryMode.DOUBLE_TAP_DIST * GalleryMode.DOUBLE_TAP_DIST) {
            _lastTapTime = 0;
            doubleTapZoom(x, y);
            return;
        }
        _lastTapTime = now;
        _lastTapX = x;
        _lastTapY = y;
        if (_controls) {
            hideControls();
            WatchUi.requestUpdate();
        } else {
            showControls();
        }
    }

    // Double tap
    private function doubleTapZoom(x, y) {
        if (_zoomCount <= 1) {
            return;
        }
        var cx = 0.5;
        var cy = 0.5;
        if (isZoomed()) {
            cx = (_vx + x - _ox).toFloat() / _lvl[0];
            cy = (_vy + y - _oy).toFloat() / _lvl[1];
        } else {
            var w = _widths[_index];
            var h = _heights[_index];
            cx = (x - (_screen - w) / 2).toFloat() / w;
            cy = (y - (_screen - h) / 2).toFloat() / h;
        }
        cx = clamp01(cx);
        cy = clamp01(cy);
        var target = 1;
        if (_zoomMode) {
            target = _zoomLevel + 1;
        }
        if (target > _zoomCount - 1) {
            resetZoom();
            showControls();
            return;
        }
        if (!_zoomMode) {
            _zoomMode = true;
            _zoomLevel = 0;
            _sub = GalleryMode.SUB_ZOOM;
        }
        zoomTo(target, cx, cy, false);
        showControls();
    }

    private function clamp01(v) {
        if (v < 0.0) {
            return 0.0;
        }
        if (v > 1.0) {
            return 1.0;
        }
        return v;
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
            resetZoom();
        }
        showControls();
    }

    function touchSwipe(direction) {
        if (_count == 0) {
            return;
        }
        if (isZoomed()) {
            if (_dragMoved) {
                _dragMoved = false;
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
            navigate(1);
        } else {
            navigate(-1);
        }
    }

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
        if (!_controls) {
            _controlsSince = System.getTimer();
        }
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

    function onHideControlsTimer() {
        _controls = false;
        WatchUi.requestUpdate();
    }

    // Next / previous picture

    function navigate(step) {
        if (_count == 0) {
            return;
        }
        resetZoom();
        _index = (_index + step + _count) % _count;
        if (_slideshow) {
            startTimer();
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

    function onSlideshowTimer() {
        if (_count == 0 || _zoomMode) {
            return;
        }
        _index = (_index + 1) % _count;
        WatchUi.requestUpdate();
    }

    // Zoom internals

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

        var cx = 0.5;
        var cy = 0.5;
        if (_zoomLevel > 0 && _lvl != null) {
            cx = (_vx + _screen / 2 - _ox).toFloat() / _lvl[0];
            cy = (_vy + _screen / 2 - _oy).toFloat() / _lvl[1];
        }
        zoomTo(newLevel, cx, cy, true);
    }

    // Set zoom level
    private function zoomTo(newLevel, cx, cy, snap) {
        _tileKeys = null;
        _tileBmps = null;
        _lvl = null;
        _zoomLevel = newLevel;

        if (newLevel == 0) {
            _sub = GalleryMode.SUB_ZOOM;
            WatchUi.requestUpdate();
            return;
        }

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
        _ox = _lvl[4];
        _oy = _lvl[5];
        if (snap) {
            _vx = placeView(cx * _lvl[0] + _ox - _screen / 2, _pw);
            _vy = placeView(cy * _lvl[1] + _oy - _screen / 2, _ph);
        } else {
            _vx = placeFree(cx * _lvl[0] + _ox - _screen / 2, _pw);
            _vy = placeFree(cy * _lvl[1] + _oy - _screen / 2, _ph);
        }

        if ((_sub == GalleryMode.SUB_PAN_H && !canPanX())
            || (_sub == GalleryMode.SUB_PAN_V && !canPanY())) {
            _sub = GalleryMode.SUB_ZOOM;
        }
        WatchUi.requestUpdate();
    }

    private function placeView(target, size) {
        if (size <= _screen) {
            return (size - _screen) / 2;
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

    private function placeFree(target, size) {
        if (size <= _screen) {
            return (size - _screen) / 2;
        }
        return clampView(target.toNumber(), size);
    }

    private function pan(dx, dy) {
        if (dx != 0 && canPanX()) {
            _vx = clampView(stepOnGrid(_vx, dx), _pw);
        }
        if (dy != 0 && canPanY()) {
            _vy = clampView(stepOnGrid(_vy, dy), _ph);
        }
        WatchUi.requestUpdate();
    }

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

    // Slideshow timer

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
