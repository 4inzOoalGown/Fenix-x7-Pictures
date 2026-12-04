// Bedienung (Fenix 7X / 7X Solar)
//
// TASTEN - normale Ansicht:
//   UP    (onPreviousPage) -> vorheriges Bild
//   DOWN  (onNextPage)     -> naechstes Bild
//   START (onSelect)       -> Zoom-Modus starten
//   UP gedrueckt halten (onMenu) -> Menue: Bildinfo / Diashow
//   BACK  (onBack)         -> Galerie verlassen
//
// TASTEN - Zoom-Modus:
//   UP / DOWN              -> Zoomstufe groesser / kleiner
//                             bzw. Ausschnitt verschieben (siehe START)
//   START                  -> wechselt: Zoom -> Hoch/Runter -> Links/Rechts
//   BACK                   -> Zoom-Modus verlassen (zurueck zu 1x)
//
// TOUCH (Connect IQ InputDelegate: onTap, onSwipe, onDrag):
//   Antippen               -> Schaltflaechen + / - ein- bzw. ausblenden
//   + / -                  -> Zoomstufe 1x / 1,5x / 2x / 3x / 4x
//   Wischen links/rechts   -> naechstes / vorheriges Bild (ohne Zoom)
//   Ziehen                 -> Ausschnitt im vergroesserten Bild verschieben
//   Wischen im Zoom        -> Ausschnitt schrittweise verschieben (Ersatz,
//                             falls das Geraet kein Ziehen meldet)
//
// Die Touch-Methoden geben true zurueck, wenn sie das Ereignis verarbeitet
// haben. Dann erzeugt das System daraus KEIN zusaetzliches Tasten-Verhalten
// (z. B. wird Wischen nach rechts nicht als "Zurueck" gewertet).

import Toybox.Lang;
import Toybox.WatchUi;

class GalleryDelegate extends WatchUi.BehaviorDelegate {

    private var _view;

    function initialize(view) {
        BehaviorDelegate.initialize();
        _view = view;
    }

    // ---------------------------------------------------------- Tasten

    function onNextPage() {
        _view.upDown(1);
        return true;
    }

    function onPreviousPage() {
        _view.upDown(-1);
        return true;
    }

    function onSelect() {
        _view.select();
        return true;
    }

    // Im Zoom-Modus: zurueck zur normalen Ansicht.
    // Sonst false = das System schliesst die App.
    function onBack() {
        if (_view.isZoomMode()) {
            _view.exitZoom();
            return true;
        }
        return false;
    }

    function onMenu() {
        if (_view.isZoomMode()) {
            return true;
        }
        var menu = new WatchUi.Menu2({:title => "Photo Gallery"});
        menu.addItem(new WatchUi.MenuItem(
            _view.isInfoOn() ? "Bildinfo aus" : "Bildinfo ein", null, :info, null));
        menu.addItem(new WatchUi.MenuItem(
            _view.isSlideshowOn() ? "Diashow stoppen" : "Diashow starten", null, :slideshow, null));
        WatchUi.pushView(menu, new GalleryMenuDelegate(_view), WatchUi.SLIDE_IMMEDIATE);
        return true;
    }

    // ---------------------------------------------------------- Touch

    function onTap(clickEvent) {
        var c = clickEvent.getCoordinates();
        _view.touchTap(c[0], c[1]);
        return true;
    }

    function onSwipe(swipeEvent) {
        _view.touchSwipe(swipeEvent.getDirection());
        return true;
    }

    // Verfuegbar ab Connect IQ API 3.3 (Fenix 7X: ja). Nur im vergroesserten
    // Bild wird das Ziehen verarbeitet; sonst bleibt es beim normalen Wischen.
    function onDrag(dragEvent) {
        var c = dragEvent.getCoordinates();
        return _view.touchDrag(dragEvent.getType(), c[0], c[1]);
    }
}

class GalleryMenuDelegate extends WatchUi.Menu2InputDelegate {

    private var _view;

    function initialize(view) {
        Menu2InputDelegate.initialize();
        _view = view;
    }

    function onSelect(item) {
        var id = item.getId();
        if (id == :info) {
            _view.toggleInfo();
        } else if (id == :slideshow) {
            _view.toggleSlideshow();
        }
        WatchUi.popView(WatchUi.SLIDE_IMMEDIATE);
    }
}
