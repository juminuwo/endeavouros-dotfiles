"""Tag ChatGPT Mini before it maps so i3 can route it without touching main windows."""

from Xlib import X, Xatom, display, error


def main():
    connection = display.Display()
    root = connection.screen().root
    role = connection.intern_atom("WM_WINDOW_ROLE")

    def inspect(window):
        try:
            # The main window uses a 24-bit visual. Electron
            # creates it hidden and sets WM_CLASS after CreateNotify.
            if window.get_geometry().depth != 32:
                return
            window.change_attributes(event_mask=X.PropertyChangeMask,
                                     onerror=error.CatchError(error.BadWindow))
            identify(window)
        except (error.BadWindow, error.BadDrawable):
            pass

    def identify(window):
        try:
            wm_class = window.get_wm_class()
            if not wm_class:
                return
            if wm_class[1] == "Chatgpt" and not window.get_full_property(role, X.AnyPropertyType):
                window.change_property(role, Xatom.STRING, 8, b"chatgpt-mini",
                                       onerror=error.CatchError(error.BadWindow))
            window.change_attributes(event_mask=0, onerror=error.CatchError(error.BadWindow))
        except error.BadWindow:
            pass

    root.change_attributes(event_mask=X.SubstructureNotifyMask)
    for child in root.query_tree().children:
        inspect(child)
    while True:
        event = connection.next_event()
        if event.type == X.CreateNotify and not event.override:
            inspect(event.window)
        elif event.type == X.PropertyNotify and event.atom == Xatom.WM_CLASS:
            identify(event.window)


if __name__ == "__main__":
    try:
        main()
    except error.ConnectionClosedError:
        pass  # X session ended.
