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

    function getInitialView() {
        var view = new GalleryView();
        return [view, new GalleryDelegate(view)];
    }
}
