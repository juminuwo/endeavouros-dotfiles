"""Share one short ASUSWRT refresh window across concurrent camera alerts."""
import asyncio
import logging

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_state_change_event

_LOGGER = logging.getLogger(__name__)
PROFILE = "sensor.camera_profile_state"
MODE = "input_select.camera_profile"
INTERVAL = 5
WINDOW = 90


class ArrivalWatch:
    def __init__(self, hass):
        self.hass = hass
        self.deadline = 0
        self.next_poll = 0
        self.timer = None
        self.lock = asyncio.Lock()
        self.warned = False

    def watching(self):
        return (self.hass.states.is_state(PROFILE, "not_home")
                and self.hass.states.is_state(MODE, "Auto"))

    @callback
    def stop(self, event=None):
        self.deadline = 0
        if self.timer is not None:
            self.timer.cancel()
            self.timer = None

    @callback
    def changed(self, event):
        if not self.watching():
            self.stop()

    async def refresh(self, *, final=False):
        async with self.lock:
            now = self.hass.loop.time()
            # Allow for small timer drift at the 90-second boundary.
            if not self.watching() or now < self.next_poll - (0.25 if final else 0):
                return
            self.next_poll = now + INTERVAL
            try:
                # The stock device_tracker entities don't poll on update_entity.
                # Use the same bound client-list refresh as ASUSWRT's 30s timer.
                entries = self.hass.config_entries.async_loaded_entries("asuswrt")
                if not entries:
                    return
                async with asyncio.timeout(INTERVAL - 1):
                    await asyncio.gather(*(e.runtime_data.update_devices() for e in entries))
                self.warned = False
            except Exception as error:
                # Don't suppress a real alert or leak router connection details.
                if not self.warned:
                    _LOGGER.warning("Extra ASUSWRT refresh failed (%s)", type(error).__name__)
                    self.warned = True

    @callback
    def tick(self):
        self.timer = None
        if not self.watching() or self.hass.loop.time() >= self.deadline:
            return
        self.hass.async_create_background_task(self.poll(), "Check for returning phones")

    async def poll(self):
        await self.refresh()
        if self.watching() and self.timer is None and self.next_poll < self.deadline:
            self.timer = self.hass.loop.call_at(self.next_poll, self.tick)

    async def start(self, call):
        if not self.watching():
            return
        now = self.hass.loop.time()
        self.deadline = now + WINDOW
        if self.timer is None:
            self.timer = self.hass.loop.call_at(now + INTERVAL, self.tick)

    async def final_check(self, call):
        if self.watching():
            await self.refresh(final=True)
            # Allow the tracker and derived presence templates to propagate.
            await asyncio.sleep(0.15)


def setup_arrivals(hass):
    watch = ArrivalWatch(hass)
    async_track_state_change_event(hass, [MODE, PROFILE], watch.changed)
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, watch.stop)
    hass.services.async_register("indoor_video", "watch_arrival", watch.start)
    hass.services.async_register("indoor_video", "check_arrival", watch.final_check)
