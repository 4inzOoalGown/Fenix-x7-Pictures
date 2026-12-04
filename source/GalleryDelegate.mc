import Toybox.Lang;
import Toybox.WatchUi;

class GalleryDelegate extends WatchUi.BehaviorDelegate {

    private var _view;

    function initialize(view) {
        BehaviorDelegate.initialize();
        _view = view;
    }

    // Buttons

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
            _view.isInfoOn() ? PhotoData.TXT_INFO_OFF : PhotoData.TXT_INFO_ON, null, :info, null));
        menu.addItem(new WatchUi.MenuItem(
            _view.isSlideshowOn() ? PhotoData.TXT_SLIDESHOW_STOP : PhotoData.TXT_SLIDESHOW_START, null, :slideshow, null));
        WatchUi.pushView(menu, new GalleryMenuDelegate(_view), WatchUi.SLIDE_IMMEDIATE);
        return true;
    }

    // Touch

    function onTap(clickEvent) {
        var c = clickEvent.getCoordinates();
        _view.touchTap(c[0], c[1]);
        return true;
    }

    function onSwipe(swipeEvent) {
        _view.touchSwipe(swipeEvent.getDirection());
        return true;
    }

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
