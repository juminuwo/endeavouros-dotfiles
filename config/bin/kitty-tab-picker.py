"""Identify Kitty's tab picker for both focus handling and session snapshots."""
from pathlib import Path


def is_tab_picker(argv):
    return bool(argv and Path(argv[0]).name == 'kitten' and argv[1:2] == ['hints']
                and '--customize-processing=::import::kitty.choose_entry' in argv
                and argv[-2:] == ['--window-title', 'Choose a tab to switch to'])


def on_focus_change(boss, window, data):
    if not data['focused'] and is_tab_picker(window.child.argv):
        boss.mark_window_for_close(window)


def toggle_picker():
    import json
    import os
    import subprocess

    def run(*args):
        return subprocess.check_output(args, text=True, timeout=2).strip()

    # Restored Kitty windows have custom WM_CLASS values. Match the X11
    # window and its per-process socket instead of guessing from the title.
    xid = int(run('xdotool', 'getwindowfocus'))
    pid = int(run('xdotool', 'getwindowpid', str(xid)))
    socket = Path(f'/tmp/kitty-{pid}')
    if not socket.is_socket() or socket.stat().st_uid != os.getuid():
        return
    remote = ('kitten', '@', '--to', f'unix:{socket}')
    action = picker_action(json.loads(run(*remote, 'ls')), xid)
    if action:
        run(*remote, *action)


def picker_action(windows, xid):
    for window in windows:
        if window['platform_window_id'] != xid or not window['is_focused']:
            continue
        for tab in window['tabs']:
            # Kitty can report a focused pane in each inactive tab too.
            if not tab['is_active']:
                continue
            for pane in tab['windows']:
                if pane['is_active']:
                    match = f"id:{pane['id']}"
                    if is_tab_picker(pane.get('cmdline')):
                        return 'close-window', '--match', match
                    return 'action', '--match', match, 'select_tab'


if __name__ == '__main__':
    toggle_picker()
