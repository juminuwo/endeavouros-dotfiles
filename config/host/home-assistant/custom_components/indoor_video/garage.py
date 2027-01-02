"""Away-only Garage motion detection and H.264 recording on a single ONVIF feed."""
import asyncio
from collections import deque
from datetime import UTC, datetime, timedelta
import logging
from threading import Event
from time import monotonic

from homeassistant.components.camera import async_get_stream_source
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED, EVENT_HOMEASSISTANT_STOP
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event

from .recorder import ROOT, LABEL, RESERVE, day_folder, prepare, finish

_LOGGER = logging.getLogger(__name__)
PRESENCE = "sensor.camera_profile_state"
MOTION = "binary_sensor.garage_example_house_garage_inside_motion_region_detection"


PRE_ROLL = 5
BUFFER_LIMIT = 4_000_000


class PreRoll:
    """Keep encoded frames starting on a keyframe, bounded by time and payload."""
    def __init__(self):
        self.packets = deque()
        self.size = 0
        self.keys = deque()

    def append(self, now, packet):
        if not self.packets and not packet.is_keyframe:
            return
        if packet.is_keyframe:
            self.keys.append(now)
        self.packets.append((now, packet))
        self.size += packet.size
        # Keep the last keyframe at or before the target start. When the
        # budget is exhausted, discard whole groups so playback stays valid.
        while self.packets and (
            self.size > BUFFER_LIMIT or now - self.packets[0][0] > 2 * PRE_ROLL
            or (len(self.keys) > 1 and self.keys[1] <= now - PRE_ROLL)
        ):
            self.pop()
            while self.packets and not self.packets[0][1].is_keyframe:
                self.pop()

    def pop(self):
        _, packet = self.packets.popleft()
        if packet.is_keyframe:
            self.keys.popleft()
        self.size -= packet.size
        return packet


def moving(before, after):
    import numpy as np

    # Cancel exposure changes. Ignore isolated noisy pixels and small clock overlays.
    delta = after.astype(np.int16) - before
    changed = np.abs(delta - np.median(delta)) > 24
    return changed.sum() >= 0.009 * changed.size


class InfraredCheck:
    """Recognise an isolated colour/monochrome switch in a completed clip."""
    def __init__(self):
        self.samples = deque(maxlen=320)

    def observe(self, now, frame, motion):
        import numpy as np

        # Sample the native H.264 chroma planes without a second frame resize.
        # Neutral U and V are both 128. Unknown formats stay ambiguous.
        colour = 1.0
        if frame.format.name in ("yuv420p", "yuvj420p"):
            levels = []
            for plane in frame.planes[1:]:
                if plane.line_size < plane.width:
                    break
                view = np.ndarray((plane.height, plane.width), dtype=np.uint8,
                                  buffer=plane, strides=(plane.line_size, 1))
                levels.append(float(np.abs(view[::16, ::16].astype(np.int16) - 128).mean()))
            if len(levels) == 2:
                colour = sum(levels) / 2
        self.samples.append((now, colour, motion))

    def isolated(self, started):
        samples = list(self.samples)
        if not samples or samples[0][0] > started - 2 or samples[-1][0] < started + 55:
            return False
        if any(b[0] - a[0] > 1 for a, b in zip(samples, samples[1:])):
            return False
        # Ambiguous colour or motion outside the settling period keeps the alert.
        before = [c for t, c, _ in samples if started - 3 <= t < started - 1.5]
        after = [c for t, c, _ in samples if t > started + 1.5]
        if len(before) < 2 or not after:
            return False
        switched = ((max(before) < 0.5 and min(after) > 3) or
                    (min(before) > 3 and max(after) < 0.5))
        return switched and not any(m for t, _, m in samples if abs(t - started) > 1.5)


def watch(url, stopped, notify, root=ROOT, clock=monotonic, isolated=None):
    """Sample four frames/s. Copy compressed packets straight to MP4 on motion."""
    if stopped.is_set():
        return
    import av

    buffer = PreRoll()
    infrared = InfraredCheck()
    last_sample = last_motion = float("-inf")
    previous = None
    hit = False
    output = None
    pending = False
    continuing = False
    options = {"rtsp_transport": "tcp"} if str(url).startswith("rtsp") else {}
    if stopped.is_set():
        return
    with av.open(str(url), options=options, timeout=(8, 8)) as src:
        stream = src.streams.video[0]
        if stream.codec_context.name != "h264":
            raise ValueError("Garage needs an H.264 profile")
        stream.codec_context.thread_count = 2
        try:
            for packet in src.demux(stream):
                if stopped.is_set():
                    break
                if packet.dts is None or packet.pts is None:
                    continue
                now = clock()
                for frame in packet.decode():
                    if now - last_sample < 0.24:
                        continue
                    sample = frame.to_ndarray(width=160, height=90, format="gray")
                    motion = previous is not None and moving(previous, sample)
                    if isolated is not None:
                        infrared.observe(now, frame, motion)
                    if motion and hit:
                        last_motion = now
                        if output is None:
                            pending = True
                    previous, hit, last_sample = sample, motion, now
                if stopped.is_set():
                    break
                if output is not None and (now - started >= 60 or size >= RESERVE - 4000000):
                    output.close()
                    output = None
                    finish(tmp, dest)
                    if isolated is not None and not continuing and infrared.isolated(started):
                        isolated(int(stamp.timestamp()))
                    continuing = pending = now - last_motion < 3
                if output is None:
                    buffer.append(now, packet)
                    if not pending or not buffer.packets:
                        continue
                    first = buffer.packets[0][0]
                    stamp = datetime.now(UTC) - timedelta(seconds=now - first)
                    dest = root / "Garage" / stamp.strftime("event-%Y%m%d-%H%M%S-%f.mp4")
                    prepare(dest)
                    if stopped.is_set():
                        break
                    tmp = day_folder(dest) / (LABEL["Garage"] + "-01-" + dest.name + ".part")
                    output = av.open(str(tmp), "w", format="mp4", options={"movflags": "+faststart"})
                    video = output.add_stream_from_template(stream)
                    started, origin, size = now, buffer.packets[0][1].dts, 0
                    pending = False
                    if not continuing:
                        notify(stamp)
                    # The triggering packet is already in the buffer. Flush
                    # it once and count 60 seconds from detection, not clip start.
                    packets = (buffer.pop() for _ in range(len(buffer.packets)))
                else:
                    packets = (packet,)
                for saved in packets:
                    saved.pts -= origin
                    saved.dts -= origin
                    saved.stream = video
                    size += saved.size
                    output.mux(saved)
        finally:
            if output is not None:
                try:
                    output.close()
                    finish(tmp, dest)
                finally:
                    tmp.unlink(missing_ok=True)


def setup_garage(hass, links):
    quiet_switches = deque(maxlen=8)
    registry = er.async_get(hass)
    wake = asyncio.Event()
    stop = Event()

    def away():
        return hass.states.is_state(PRESENCE, "not_home")

    @callback
    def changed(event):
        if not away():
            stop.set()
        wake.set()

    @callback
    def detected(stamp):
        if away() and not stop.is_set():
            # The installed Tasker project accepts Garden/<key>/<timestamp>.
            # GarageInside is a reserved local key, never a Reolink entry ID.
            data = links(f"/security-clip/Garden/GarageInside/{stamp:%Y%m%d%H%M%S}")
            hass.bus.async_fire("indoor_video_garage_motion", {**data, "clip_start": int(stamp.timestamp())})

    async def run():
        while True:
            wake.clear()
            if not away():
                await wake.wait()
                continue
            stop.clear()
            try:
                sensor = registry.async_get(MOTION)
                if sensor and sensor.device_id:
                    for entry in er.async_entries_for_device(registry, sensor.device_id):
                        state = hass.states.get(entry.entity_id)
                        if (entry.domain != "camera" or entry.platform != "onvif" or
                                not state or state.state in ("unavailable", "unknown")):
                            continue
                        url = await async_get_stream_source(hass, entry.entity_id)
                        if url and away() and not stop.is_set():
                            await asyncio.to_thread(
                                watch, url, stop,
                                lambda stamp: hass.loop.call_soon_threadsafe(detected, stamp),
                                isolated=lambda key: hass.loop.call_soon_threadsafe(quiet_switches.append, key),
                            )
                        break
            except Exception as err:
                # Never log an authenticated stream URL.
                _LOGGER.warning("Garage video retry (%s)", type(err).__name__)
            if not stop.is_set():
                try:
                    await asyncio.wait_for(wake.wait(), timeout=10)
                except TimeoutError:
                    pass

    @callback
    def start(event):
        task = hass.async_create_background_task(run(), "Garage motion monitor")

        @callback
        def shutdown(event):
            stop.set()
            task.cancel()

        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, shutdown)

    async_track_state_change_event(hass, [PRESENCE], changed)
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, start)
    return quiet_switches
