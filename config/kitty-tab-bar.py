"""Use Kitty's optional + button for the native tab picker."""
from kitty.fast_data_types import (
    GLFW_MOUSE_BUTTON_LEFT, GLFW_PRESS, GLFW_RELEASE, get_boss, get_options,
    get_tab_being_dragged, get_window_being_dragged,
)
from kitty.tab_bar import TabBar, as_rgb, draw_tab_with_separator
from kitty.tabs import TabManager


SHORTCUT = 'Ctrl+Shift+P'


def picker_label(space):
    label = SHORTCUT if space >= len(SHORTCUT) else 'Tabs' if space >= 4 else '≡'
    return f' {label} ' if space >= len(label) + 2 else label


def draw_tab(data, screen, tab, before, limit, index, last, extra):
    if tab.tab_id == -1 and not get_window_being_dragged()[1]:
        label = picker_label(limit)
        screen.cursor.fg = as_rgb(0x191724)
        screen.cursor.bg = as_rgb(0x9CCFD8)
        screen.cursor.bold, screen.cursor.italic = True, False
        screen.draw(label)
        return screen.cursor.x - 1
    if get_options().tab_bar_show_new_tab_button and not get_window_being_dragged()[1]:
        index -= 1
    return draw_tab_with_separator(data, screen, tab, before, limit, index, last, extra)


# Move the synthetic button before layout so Kitty also moves its click target.
# Keep the normal trailing drop target while dragging a window.
layout = getattr(TabBar.update_horizontal, 'original', TabBar.update_horizontal)


def update_horizontal(bar, tabs):
    if (bar.draw_func_is_custom and tabs and tabs[-1].tab_id == -1
            and not get_window_being_dragged()[1]):
        tabs = tabs[-1:] + tabs[:-1]
    return layout(bar, tabs)


update_horizontal.original = layout
TabBar.update_horizontal = update_horizontal


# Kitty exposes custom drawing but hardcodes new_tab() on synthetic tab clicks.
# Keep the original method across config reloads and pass through all other events.
original = getattr(TabManager.handle_tab_bar_mouse, 'original', TabManager.handle_tab_bar_mouse)


def handle_mouse(manager, x, y, button, modifiers, action):
    if button == GLFW_MOUSE_BUTTON_LEFT and get_options().tab_bar_style == 'custom':
        hit = (manager.tab_bar.tab_id_at(int(x), int(y)) == -1
               and not get_tab_being_dragged()[0] and not get_window_being_dragged()[1])
        if action == GLFW_PRESS:
            manager.picker_pressed = hit
            if hit:
                return
        elif action == GLFW_RELEASE and getattr(manager, 'picker_pressed', False):
            manager.picker_pressed = False
            if hit:
                get_boss().select_tab()
            return
    return original(manager, x, y, button, modifiers, action)


handle_mouse.original = original
TabManager.handle_tab_bar_mouse = handle_mouse
