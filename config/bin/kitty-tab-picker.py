"""Identify Kitty's tab picker for both focus handling and session snapshots."""
from pathlib import Path


def is_tab_picker(argv):
    return bool(argv and Path(argv[0]).name == 'kitten' and argv[1:2] == ['hints']
                and '--customize-processing=::import::kitty.choose_entry' in argv
                and argv[-2:] == ['--window-title', 'Choose a tab to switch to'])


def on_focus_change(boss, window, data):
    if not data['focused'] and is_tab_picker(window.child.argv):
        boss.mark_window_for_close(window)
