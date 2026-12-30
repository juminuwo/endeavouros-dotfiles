"""Detect the wall lantern independently of camera day/night mode."""
from datetime import timedelta
from io import BytesIO

import probatio
from PIL import Image, ImageStat

from homeassistant.components.binary_sensor import BinarySensorEntity, PLATFORM_SCHEMA as BASE
from homeassistant.components.camera import async_get_image
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

PLATFORM_SCHEMA = BASE.extend({probatio.Required("camera"): cv.entity_id})
SCAN_INTERVAL = timedelta(seconds=2)


def classify(data, was_on):
    # Rectangles calibrated on the 1536x576 fluent stream. Refuse a changed crop.
    with Image.open(BytesIO(data)) as frame:
        if frame.size != (1536, 576):
            raise ValueError("Unexpected garden camera size")
        def mean(box):
            return ImageStat.Stat(frame.crop(box).convert("L")).mean[0]
        lamp = mean((266, 83, 282, 97))
        reference = mean((291, 82, 304, 95))
    # Hysteresis avoids chatter during the camera's colour/IR transition.
    return lamp >= (155 if was_on else 190) and lamp-reference >= (48 if was_on else 72)


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([Lantern(config["camera"])], True)


class Lantern(BinarySensorEntity):
    _attr_name = "Garden wall lantern"
    _attr_unique_id = "garden_wall_lantern"
    _attr_is_on = None

    def __init__(self, camera):
        self.camera = camera
        self.pending = None
        self.failures = 0

    async def async_update(self):
        states = self.hass.states
        if (states.is_state("sun.sun", "above_horizon")
                or states.is_state("sensor.household_wifi_presence", "not_home")):
            self.pending = None
            self.failures = 0
            self._attr_available = True
            self._attr_is_on = False
            return
        try:
            if not (states.is_state("sun.sun", "below_horizon")
                    and states.is_state("sensor.household_wifi_presence", "home")):
                raise ValueError("Waiting for presence and sun sensors")
            frame = await async_get_image(self.hass, self.camera, timeout=4)
            seen = await self.hass.async_add_executor_job(classify, frame.content, self.is_on)
        except (HomeAssistantError, OSError, ValueError, TimeoutError):
            self.pending = None
            self.failures += 1
            if self.failures >= 5:
                self._attr_available = False
            return
        self.failures = 0
        if seen == self.pending:
            self._attr_is_on = seen
            self._attr_available = True
        self.pending = seen
