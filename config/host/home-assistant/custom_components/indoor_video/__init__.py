"""Local recording and authenticated playback."""
import asyncio
from datetime import datetime, UTC
import logging

from homeassistant.components.panel_custom import async_register_panel
from homeassistant.core import SupportsResponse
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from .recorder import capture, source, ROOT, ROOMS

_LOGGER = logging.getLogger(__name__)

def links(clip):
    # The installed Tasker 4.0.0 allowlist requires a date-shaped route.
    # Year 0000 is reserved for live view and cannot name a real recording.
    directory, name = clip.rsplit("/", 1)
    start = len("event-") if name.startswith("event-") else 0
    live = name[:start] + "0000" + name[start+4:]
    return {"clip": clip, "live": directory + "/" + live}


async def async_setup(hass, config):
    await async_register_panel(hass, "security-clip", "security-clip",
                               module_url="/local/security-clip.js?v=4", embed_iframe=False)
    active = {}
    def away():
        return hass.states.is_state("sensor.household_wifi_presence", "not_home")

    async def record(room, sensor, path):
        try:
            while away():
                await capture(source(room), path, away)
                if not hass.states.is_state(sensor, "on"):
                    break
                path = new_path(room)
                active[room]["path"] = path
        except Exception:
            _LOGGER.exception("Recording failed in %s", room)
        finally:
            active.pop(room, None)

    def new_path(room):
        name = datetime.now(UTC).strftime("event-%Y%m%d-%H%M%S-%f.mp4")
        return ROOT / ROOMS[room][1] / name

    async def event(call):
        room = call.data["room"]
        if not away():
            return {}
        if room == "Garden":
            entry = next(e for e in hass.config_entries.async_entries("reolink")
                         if e.title.endswith("Garden"))
            from homeassistant.util import dt as dt_util
            at = dt_util.as_local(datetime.fromtimestamp(int(call.data["timestamp"]), UTC))
            return links(f"/security-clip/Garden/{entry.entry_id}/{at:%Y%m%d%H%M%S}")
        if room not in ROOMS:
            return {}
        if room not in active:
            path = new_path(room)
            active[room] = {"path": path}
            active[room]["task"] = hass.async_create_background_task(
                record(room, call.data["sensor"], path), "Record " + room)
        path = active[room]["path"]
        return links("/security-clip/" + path.parent.name + "/" + path.name)

    async def shutdown(event):
        tasks = [a["task"] for a in active.values()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, shutdown)
    hass.services.async_register("indoor_video", "event", event,
                                 supports_response=SupportsResponse.ONLY)
    return True
