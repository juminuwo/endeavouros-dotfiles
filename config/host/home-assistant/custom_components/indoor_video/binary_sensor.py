"""Living Room movement outside the crate. No video is retained by this sensor."""
import asyncio
import logging
from threading import Event
from time import monotonic

from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_state_change_event

from .arrival import PROFILE
from .recorder import source

_LOGGER = logging.getLogger(__name__)

# Percentages of the full frame, clockwise from the open crate door's top left.
# Keep the doorway, floor in front of the crate and desk outside the exclusion.
CRATE = ((61, 17), (75, 15), (92, 19), (93, 53), (88, 66), (74, 55), (61, 54))
WIDTH, HEIGHT = 240, 135


def included_pixels():
    import numpy as np
    from PIL import Image, ImageDraw

    area = Image.new("L", (WIDTH, HEIGHT), 1)
    ImageDraw.Draw(area).polygon(
        [(round(x * WIDTH / 100), round(y * HEIGHT / 100)) for x, y in CRATE], fill=0
    )
    return np.asarray(area, dtype=bool)


def movement(previous, current, included):
    import numpy as np

    # Exclude the crate from both the exposure estimate and motion count.
    delta = current[included].astype(np.int16) - previous[included]
    return np.count_nonzero(np.abs(delta - np.median(delta)) > 22) >= 0.005 * delta.size


def monitor(stopped, publish):
    if stopped.is_set():
        return
    import av

    included = included_pixels()
    last = float("-inf")
    previous = None
    hit = active = False
    with av.open(source("Living room"), options={"rtsp_transport": "tcp"}, timeout=(8, 8)) as feed:
        video = feed.streams.video[0]
        video.codec_context.thread_count = 2
        for frame in feed.decode(video=0):
            if stopped.is_set():
                return
            now = monotonic()
            if now - last < 0.24:
                continue
            sample = frame.to_ndarray(width=WIDTH, height=HEIGHT, format="gray")
            changed = previous is not None and movement(previous, sample, included)
            # Two successive changes reject isolated frames and clock updates.
            detected = changed and hit
            if previous is None or detected != active:
                publish(detected)
            previous, last, hit, active = sample, now, changed, detected


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([LivingRoomMotion()])


class LivingRoomMotion(BinarySensorEntity):
    _attr_name = "Living room zone motion"
    _attr_unique_id = "indoor_video_living_room_zone_motion"
    _attr_device_class = BinarySensorDeviceClass.MOTION
    _attr_should_poll = False
    _attr_is_on = False

    async def async_added_to_hass(self):
        self._wake = asyncio.Event()
        self._stop = Event()
        self._closing = False
        self.async_on_remove(async_track_state_change_event(self.hass, [PROFILE], self._changed))
        self.async_on_remove(self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._shutdown))
        self.async_on_remove(self._shutdown)
        self.hass.async_create_background_task(self._run(), "Living room zone motion")

    @callback
    def _shutdown(self, event=None):
        self._closing = True
        self._stop.set()
        self._wake.set()

    @callback
    def _changed(self, event):
        if not self.hass.states.is_state(PROFILE, "not_home"):
            self._stop.set()
            self._attr_available = True
            self._attr_is_on = False
            self.async_write_ha_state()
        self._wake.set()

    @callback
    def _publish(self, stop, active):
        if stop.is_set() or not self.hass.states.is_state(PROFILE, "not_home"):
            return
        self._attr_available = active is not None
        self._attr_is_on = bool(active)
        self.async_write_ha_state()

    async def _run(self):
        while not self._closing:
            self._wake.clear()
            if not self.hass.states.is_state(PROFILE, "not_home"):
                await self._wake.wait()
                continue
            stop = self._stop = Event()
            try:
                await asyncio.to_thread(monitor, stop, lambda active:
                    self.hass.loop.call_soon_threadsafe(self._publish, stop, active))
            except Exception as err:
                if not stop.is_set() and self.available:
                    _LOGGER.warning("Living room zone monitor retry (%s)", type(err).__name__)
            if not stop.is_set():
                self._publish(stop, None)
                try:
                    await asyncio.wait_for(self._wake.wait(), timeout=10)
                except TimeoutError:
                    pass
