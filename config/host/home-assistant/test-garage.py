"""Synthetic footage only. Run in HA with /config as cwd."""
from pathlib import Path
from threading import Event
import subprocess
import tempfile
from unittest.mock import patch

from custom_components.indoor_video import garage, media_source, links

with tempfile.TemporaryDirectory(dir=garage.ROOT, prefix=".garage-test-") as tmp:
    root = Path(tmp)
    events = []
    for kind in ("color=gray", "testsrc2"):
        source = root / "sample.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        kind + ("=" if kind == "testsrc2" else ":") + "size=320x180:rate=15",
                        "-t", "6", "-c:v", "libx264", "-g", "15", "-bf", "0", str(source)], check=True)
        ticks = iter(n/15 for n in range(120))
        if kind == "testsrc2":
            stop = Event()
            stop.set()
            garage.watch(source, stop, events.append, root, lambda: next(ticks))
            assert not events
        garage.watch(source, Event(), events.append, root, lambda: next(ticks))
        if kind == "color=gray":
            assert not events
    assert len(events) == 1, events
    stamp = events[0]
    clip = links(f"/security-clip/Garden/GarageInside/{stamp:%Y%m%d%H%M%S}")
    assert "GarageInside/0000" in clip["live"]
    files = list(root.glob("*/*.mp4"))
    assert len(files) == 1 and not list(root.glob("*/*.part"))
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(files[0]),"-f","null","-"],check=True)
    with patch.object(media_source, "ROOT", root):
        listing = media_source.browse("Garage/"+files[0].parent.name)
        assert listing.children[0].title.endswith(" Motion")
        assert media_source.thumbnail(*listing.children[0].thumbnail.split("/")[-3:]).startswith(b"\xff\xd8")
    print("Static, stopped, motion, clip, decode, listing, thumbnail and Tasker route passed")

# Exercise the actual presence listener and registry lookup without a live stream.
import asyncio
from types import SimpleNamespace as Obj
from unittest.mock import Mock, AsyncMock

async def lifecycle():
    hass = Mock()
    hass.loop = asyncio.get_running_loop()
    hass.async_create_background_task = lambda coro, name: asyncio.create_task(coro)
    hass.states.is_state.return_value = False
    hass.states.get.return_value = Obj(state="idle")
    callbacks = {}
    hass.bus.async_listen_once.side_effect = lambda name, fn: callbacks.update({name:fn})
    finished = Event()
    started = asyncio.Event()
    def fake_stream(url, stop, notify, *, isolated):
        notify(garage.datetime.now(garage.UTC))
        hass.loop.call_soon_threadsafe(started.set)
        if stop.wait(2):
            finished.set()
    camera = Obj(domain="camera", platform="onvif", entity_id="camera.sample")
    with patch.object(garage.er, "async_get", return_value=Mock()), \
         patch.object(garage.er, "async_entries_for_device", return_value=[camera]), \
         patch.object(garage, "async_track_state_change_event") as listener, \
         patch.object(garage, "async_get_stream_source", AsyncMock(return_value="fake")) as source, \
         patch.object(garage, "watch", fake_stream):
        garage.setup_garage(hass, links)
        callbacks[garage.EVENT_HOMEASSISTANT_STARTED](None)
        await asyncio.sleep(0)
        source.assert_not_called()
        hass.states.is_state.return_value = True
        listener.call_args.args[-1](None)
        await asyncio.wait_for(started.wait(),2)
        hass.bus.async_fire.assert_called_once()
        hass.states.is_state.return_value = False
        listener.call_args.args[-1](None)
        assert await asyncio.to_thread(finished.wait, 2)
        callbacks[garage.EVENT_HOMEASSISTANT_STOP](None)
        await asyncio.sleep(0)
        print("Home, away, active camera, one motion event and stopping on return passed")

asyncio.run(lifecycle())

# A motion burst ten seconds into a 75-second feed must include the preceding
# static frames as well as a full minute after detection, with no duplicate frame.
import av
from datetime import datetime, UTC

with tempfile.TemporaryDirectory(dir=garage.ROOT, prefix=".preroll-test-") as tmp:
    root = Path(tmp)
    source = root / "input.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
        "color=gray:size=320x180:rate=10:duration=10[a];"
        "testsrc2=size=320x180:rate=10:duration=3[b];"
        "color=gray:size=320x180:rate=10:duration=62[c];"
        "[a][b][c]concat=n=3:v=1:a=0", "-g", "10", "-bf", "0",
        "-c:v", "libx264", "-sc_threshold", "0", str(source)], check=True)
    ticks = iter(n / 10 for n in range(755))
    events = []
    garage.watch(source, Event(), lambda t: events.append((datetime.now(UTC)-t).total_seconds()),
                 root, lambda: next(ticks))
    assert len(events) == 1 and 5 <= events[0] < 6.1, events
    clip, = root.glob("*/*.mp4")
    with av.open(str(clip)) as recorded:
        times = []
        motion = []
        for frame in recorded.decode(video=0):
            times.append(frame.time)
            if frame.to_ndarray(format="gray").std() > 16:
                motion.append(frame.time)
    assert 4.9 <= motion[0] <= 5.1, motion[0]
    assert 65 <= times[-1] < 66 and all(a < b for a,b in zip(times,times[1:]))
    print(f"Decoded {len(times)} frames. First movement at {motion[0]}s, last frame at {times[-1]}s")

buffer = garage.PreRoll()
for n in range(120):
    buffer.append(n / 10, Obj(is_keyframe=n % 10 == 0, size=150000))
    assert buffer.size <= garage.BUFFER_LIMIT
    assert not buffer.packets or buffer.packets[0][1].is_keyframe
buffer.append(12, Obj(is_keyframe=True, size=garage.BUFFER_LIMIT + 1))
assert buffer.size == 0 and not buffer.packets
print("Compressed payload cap and keyframe eviction passed")

for before, after in [(0, 5), (5, 0)]:
    check = garage.InfraredCheck()
    for i in range(-20, 241):
        check.samples.append((i / 4, before if i < 0 else after, i in (-1, 0)))
    assert check.isolated(0)
    check.samples.append((60.25, after, True))
    assert not check.isolated(0)
    check.samples.pop()
    check.samples.append((62, after, False))
    assert not check.isolated(0)
for level in (0, 1, 5):
    check = garage.InfraredCheck()
    check.samples.extend((i / 4, level, i == 0) for i in range(-20, 241))
    assert not check.isolated(0)
print("Both IR switches, later movement, missing samples and unchanged modes passed")
