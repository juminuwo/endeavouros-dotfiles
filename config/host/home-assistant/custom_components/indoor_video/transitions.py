"""Filter motion-only alerts around day/night switches."""
from collections import deque

from homeassistant.core import SupportsResponse, callback
from homeassistant.helpers.event import async_track_state_change_event

# Record transitions even while disarmed so a switch just before arming counts.
ROOMS = {
    "Kitchen": ("sensor.kitchen_example_house_kitchen_day_night_state",
                "binary_sensor.kitchen_example_house_kitchen_motion"),
    "Living room": ("sensor.example_house_living_room_day_night_state",
                    "binary_sensor.living_room_zone_motion"),
}
WINDOW = 10


class History:
    def __init__(self):
        self.switches = deque(maxlen=128)
        self.motion = deque(maxlen=1024)

    def suppress(self, detected):
        if not any(abs(t - detected) <= WINDOW for t in self.switches):
            return False
        # The first episode includes short gaps bridged by the two-second
        # activity delay. Later episodes get their own independent alert.
        end = None
        for t, active in self.motion:
            if t < detected:
                continue
            if end is not None and t - end > 2:
                break
            end = None if active else t
        if end is None:
            return False
        # Overlapping transition windows can cover a rapid day/night/day cycle.
        until = detected
        for t in self.switches:
            if t - WINDOW <= until:
                until = max(until, t + WINDOW)
        return end <= until


def setup_transitions(hass, quiet_switches=()):
    histories = {room: History() for room in ROOMS}

    @callback
    def changed(event):
        old, new = event.data["old_state"], event.data["new_state"]
        if not new or not old or new.state == old.state:
            return
        for room, (mode, motion) in ROOMS.items():
            if new.entity_id == mode and {old.state, new.state} == {"day", "night"}:
                histories[room].switches.append(new.last_changed.timestamp())
            elif new.entity_id == motion and new.state in ("on", "off"):
                histories[room].motion.append((new.last_changed.timestamp(), new.state == "on"))

    async_track_state_change_event(hass, [key for pair in ROOMS.values() for key in pair], changed)

    async def check(call):
        if call.data["room"] == "Garage":
            return {"suppress": int(call.data["timestamp"]) in quiet_switches}
        history = histories.get(call.data["room"])
        return {"suppress": bool(history and history.suppress(float(call.data["timestamp"])))}

    hass.services.async_register("indoor_video", "transition_filter", check,
                                 supports_response=SupportsResponse.ONLY)
