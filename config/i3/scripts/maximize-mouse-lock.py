"""Block i3's mouse move and resize gestures on workspace-maximized windows."""

import asyncio
from contextlib import suppress
import json
import subprocess

from Xlib import X, display, error


def maximized_clients(node):
    mark_prefix = f"_i3_maximize_{node['id']}_"
    if node["window"] and any(mark.startswith(mark_prefix) for mark in node["marks"]):
        yield node["window"]
    for child in node["nodes"] + node["floating_nodes"]:
        yield from maximized_clients(child)


def update_grabs(connection, grabbed):
    tree = json.loads(subprocess.check_output(["i3-msg", "-t", "get_tree"]))
    frames = set()
    for xid in maximized_clients(tree):
        client = connection.create_resource_object("window", xid)
        try:
            frame = client.query_tree().parent
            if frame.get_wm_class() == ("i3-frame", "i3-frame"):
                frames.add(frame)
        except error.BadWindow:
            continue  # The window closed after get_tree.

    for frame in grabbed - frames:
        for button in (1, 3):
            frame.ungrab_button(button, X.AnyModifier, onerror=error.CatchError(error.BadWindow))
    for frame in frames - grabbed:
        for button in (1, 3):
            frame.grab_button(
                button, X.AnyModifier, False, X.ButtonPressMask,
                X.GrabModeSync, X.GrabModeAsync, X.NONE, X.NONE,
                onerror=error.CatchError(error.BadWindow),
            )
    connection.flush()
    return frames


def handle_clicks(connection):
    while connection.pending_events():
        event = connection.next_event()
        if event.type == X.ButtonPress:
            # i3 uses Alt on the client, and bare clicks on its frame.
            # Replay ordinary client clicks so the app still receives them.
            drag = event.state & X.Mod1Mask or event.child == X.NONE
            connection.allow_events(X.AsyncPointer if drag else X.ReplayPointer, event.time)
            connection.flush()


async def watch():
    connection = display.Display()
    loop = asyncio.get_running_loop()
    x_socket = connection.fileno()

    def on_x_events():
        try:
            handle_clicks(connection)
        except error.ConnectionClosedError:
            loop.remove_reader(x_socket)

    loop.add_reader(x_socket, on_x_events)
    try:
        subscription = await asyncio.create_subprocess_exec(
            "i3-msg", "-r", "-m", "-t", "subscribe", '["window","tick"]',
            stdout=asyncio.subprocess.PIPE,
        )
        grabbed = set()
        async for line in subscription.stdout:
            event = json.loads(line)
            if event.get("first") or event.get("change") in {"mark", "close", "floating", "move"}:
                grabbed = update_grabs(connection, grabbed)
                on_x_events()
    finally:
        loop.remove_reader(x_socket)
        with suppress(error.ConnectionClosedError):
            connection.close()


if __name__ == "__main__":
    asyncio.run(watch())
