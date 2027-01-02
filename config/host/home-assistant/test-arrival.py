"""Simulate alert windows without arming cameras, touching the router or sending pushes."""
import asyncio
from pathlib import Path
from types import SimpleNamespace as Obj
from unittest.mock import Mock

import yaml

from custom_components.indoor_video.arrival import ArrivalWatch, MODE, PROFILE, WINDOW


class Clock:
    def __init__(self):
        self.now = 0
        self.pending = []
        self.tasks = []

    def time(self):
        return self.now

    def call_at(self, when, fn):
        assert when > self.now
        handle = Obj(at=when, run=fn)
        self.pending.append(handle)
        handle.cancel = lambda: self.pending.remove(handle)
        return handle

    def spawn(self, coro, name):
        self.tasks.append(coro)

    async def advance(self, end):
        while self.pending and self.pending[0].at <= end:
            assert len(self.pending) == 1
            handle = self.pending.pop()
            self.now = handle.at
            handle.run()
            while self.tasks:
                await self.tasks.pop()
        self.now = end


async def simulate():
    clock = Clock()
    states = {MODE:"Auto", PROFILE:"not_home"}
    polls = []

    async def update_devices():
        polls.append(clock.now)

    router = Obj(runtime_data=Obj(update_devices=update_devices))
    hass = Mock(loop=clock, async_create_background_task=clock.spawn)
    hass.states.is_state.side_effect = lambda key, value: states[key] == value
    hass.config_entries.async_loaded_entries.return_value = [router]
    watch = ArrivalWatch(hass)
    await watch.start(None)
    await clock.advance(90)
    await asyncio.gather(watch.final_check(None), watch.final_check(None))
    await clock.advance(110)
    assert polls == list(range(5,91,5)), polls
    assert not clock.pending
    hass.config_entries.async_loaded_entries.assert_called_with("asuswrt")
    print("One detection: 18 refreshes including the final check, then idle")

    polls.clear()
    await watch.start(None)
    await clock.advance(119)
    await watch.start(None)
    await clock.advance(122)
    await watch.start(None)
    await clock.advance(200)
    await watch.final_check(None)
    await clock.advance(211)
    assert polls == list(range(115,211,5)), polls
    await clock.advance(220)
    assert not clock.pending and polls[-1] == 210
    print("Overlapping alerts share one loop and extend the deadline")

    for delay in (54.4, 78.6):
        polls.clear()
        start = clock.now
        states[PROFILE] = "not_home"
        await watch.start(None)
        await clock.advance(start + delay)
        states[PROFILE] = "home"
        watch.changed(None)
        await clock.advance(start + 90)
        await watch.final_check(None)
        assert polls[-1] <= start + delay and not clock.pending
    print("Both observed returns disarm within the new window")

    polls.clear()
    for mode, effective in [("Home","home"),("Auto","unknown"),("Away","not_home"),("Auto","home")]:
        states.update({MODE:mode, PROFILE:effective})
        await watch.start(None)
        await watch.final_check(None)
        assert not clock.pending and not polls
    states.update({MODE:"Auto",PROFILE:"not_home"})
    await watch.start(None)
    watch.stop()
    assert not clock.pending
    print("No extra polling at home, unknown, manual Away or after shutdown")


automation = yaml.safe_load(Path("video-automation.yaml").read_text())[0]
actions = automation["actions"]
wait = next(i for i, step in enumerate(actions) if "wait_template" in step)
assert WINDOW == 90 and actions[wait]["timeout"] == "00:01:30"
assert actions[wait-1]["action"] == "indoor_video.watch_arrival"
assert actions[wait+2]["action"] == "indoor_video.check_arrival"
assert actions[wait+3]["entity_id"] == PROFILE
asyncio.run(simulate())
