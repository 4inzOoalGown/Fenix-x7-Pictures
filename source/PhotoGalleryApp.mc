// Photo Gallery fuer Garmin Fenix 7X (Fenix 7 ueber einstellungen.ini)
// Einstiegspunkt der Watch-App.

import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

class PhotoGalleryApp extends Application.AppBase {

    function initialize() {
        AppBase.initialize();
    }

    function onStart(state) {
    }

    function onStop(state) {
    }

    // Erste Ansicht: die Galerie mit ihrem Tasten-Delegate.
    function getInitialView() {
        var view = new GalleryView();
        return [view, new GalleryDelegate(view)];
    }
}
