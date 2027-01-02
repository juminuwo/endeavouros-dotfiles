"""Exercise zone detection and day/night filtering without accessing any camera."""
import asyncio
from pathlib import Path
from threading import Event
from types import SimpleNamespace as Obj
from unittest.mock import Mock, patch

import jinja2
import numpy as np
import yaml

from custom_components.indoor_video import binary_sensor as zone, transitions

included = zone.included_pixels()
blank = np.zeros((zone.HEIGHT, zone.WIDTH), dtype=np.uint8)
crate = blank.copy()
crate[34:68, 175:215] = 185
floor = blank.copy()
floor[100:119, 183:228] = 145
door = blank.copy()
door[26:97, 12:32] = 180
desk = blank.copy()
desk[70:90, 93:138] = 190
assert not zone.movement(blank, crate, included)
assert not zone.movement(blank, blank+60, included)
assert all(zone.movement(crate, sample, included) for sample in (door, floor, desk))

def simulate(samples, stopped=False):
    def frames(video):
        for sample in samples:
            yield Obj(to_ndarray=lambda **kwargs: sample)
    stop = Event()
    if stopped:
        stop.set()
    events = []
    with patch("av.open") as stream, patch.object(zone, "monotonic", side_effect=range(50)):
        stream.return_value.__enter__.return_value.decode.side_effect = frames
        zone.monitor(stop, events.append)
        if stopped:
            stream.assert_not_called()
    return events

assert simulate([blank, door], True) == []
assert simulate([blank, crate, blank, crate, blank]) == [False]
assert simulate([blank, door, blank, blank]) == [False, True, False]
print("Crate and brightness changes ignored. Open door, desk and foreground detected.")

def suppress(switches, changes):
    data = transitions.History()
    data.switches.extend(switches)
    data.motion.extend(changes)
    return data.suppress(100)

for shift in (-10, -4, 0, 4, 10):
    assert suppress([100+shift], [(99.99, True), (100+shift+10, False)])
    assert not suppress([100+shift], [(99.99, True), (111+shift, False)])
assert not suppress([89,111], [(101,False)])
assert not suppress([106], [(99.99,True)])
assert not suppress([106], [(100,True),(115,False),(116,True),(130,False)])
assert suppress([106], [(100,True),(103,False),(118,True),(140,False)])
assert not suppress([106], [(118,True),(140,False)])
later = transitions.History()
later.switches.append(106)
later.motion.extend([(100,True),(103,False),(118,True),(140,False)])
assert not later.suppress(118)
automation = yaml.safe_load(Path("video-automation.yaml").read_text())[0]
guard = next(step["if"] for step in automation["actions"] if "alert_type ==" in step.get("if",""))
for camera in ["Living room","Kitchen","Garage","Garden"]:
    for kind in ["Person","Motion"]:
        actual = jinja2.Template(guard).render(camera_name=camera,alert_type=kind)
        assert actual == str(camera in ("Living room","Kitchen","Garage") and kind=="Motion")
print("Both transition directions, sustained and repeat motion, person and camera bypass passed")

async def lifecycle():
    sensor = zone.LivingRoomMotion()
    sensor.hass = Mock(loop=asyncio.get_running_loop())
    sensor.hass.states.is_state.return_value = False
    sensor.async_write_ha_state = Mock()
    workers = []
    def spawn(coro, name):
        workers.append(asyncio.create_task(coro))
    sensor.hass.async_create_background_task = spawn
    ready = asyncio.Event()
    done = Event()
    def stream(stop,publish):
        publish(False)
        publish(True)
        sensor.hass.loop.call_soon_threadsafe(ready.set)
        if stop.wait(2):
            done.set()
    with patch.object(zone, "monitor", side_effect=stream) as run, patch.object(zone, "async_track_state_change_event"):
        await sensor.async_added_to_hass()
        await asyncio.sleep(0)
        run.assert_not_called()
        sensor.hass.states.is_state.return_value = True
        sensor._changed(None)
        await asyncio.wait_for(ready.wait(), 2)
        assert sensor.is_on
        sensor.hass.states.is_state.return_value = False
        sensor._changed(None)
        assert not sensor.is_on and await asyncio.to_thread(done.wait,2)
        sensor._shutdown()
        await asyncio.gather(*workers)
        print("No disarmed reads, active detection and disarm cleanup passed")

asyncio.run(lifecycle())
