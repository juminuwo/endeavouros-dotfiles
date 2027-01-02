"""Present the exported MP4 tree as camera, day and recording in HA Media."""
import asyncio
from datetime import datetime, timedelta
import re
import subprocess

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.media_player import MediaClass, MediaType
from homeassistant.components.media_player.errors import BrowseError
from homeassistant.components.media_source import BrowseMediaSource, MediaSource

from .recorder import LABEL, ROOT, detection_label

DOMAIN = "indoor_video"
ARCHIVE_TITLE = "Home Assistant recordings (no SD card)"
TIMES = re.compile(r"([0-9]{6})-([0-9]{6})")


def directory(key, title, children=None):
    return BrowseMediaSource(
        domain=DOMAIN, identifier=key, title=title, media_class=MediaClass.DIRECTORY,
        media_content_type=MediaType.PLAYLIST, can_expand=True, can_play=False,
        children=children,
    )


def date_of(day):
    if not re.fullmatch("[0-9]{8}", day):
        raise ValueError
    return datetime.strptime(day, "%m%d%Y")


def recordings(room, day):
    folder = ROOT / day
    if folder.is_symlink() or not folder.is_dir():
        return
    prefix = LABEL[room] + "-01-"
    for path in folder.glob(prefix + "*.mp4"):
        match = TIMES.fullmatch(path.stem[len(prefix):])
        if match and not path.is_symlink() and path.is_file():
            yield match, path


def browse(key):
    if not key:
        return directory(None, ARCHIVE_TITLE, [
            directory(room, room.replace("-", " ")) for room in LABEL
        ])
    room, _, day = key.partition("/")
    if room not in LABEL:
        raise BrowseError("Unknown camera")
    title = room.replace("-", " ")
    if not day:
        days = []
        for folder in ROOT.iterdir():
            try:
                date = date_of(folder.name)
            except ValueError:
                continue
            if next(recordings(room, folder.name), None):
                days.append((date, directory(f"{room}/{folder.name}", date.strftime("%Y/%m/%d"))))
        return directory(room, title, [node for _, node in sorted(days, reverse=True)])
    try:
        date = date_of(day)
    except ValueError as err:
        raise BrowseError("Invalid date") from err
    children = []
    for match, path in recordings(room, day):
        try:
            start, end = (datetime.strptime(t, "%H%M%S") for t in match.groups())
        except ValueError:
            continue
        duration = (end - start) % timedelta(days=1)
        detection = detection_label(room, path)
        children.append(BrowseMediaSource(
            domain="media_source", identifier=f"local/Security/{day}/{path.name}",
            title=f"{start.time()} {duration} {detection}", media_class=MediaClass.VIDEO,
            media_content_type="video/mp4", can_play=True, can_expand=False,
            thumbnail=f"/api/indoor_video/{room}/{day}/{match[0]}",
        ))
    children.sort(key=lambda child: child.title, reverse=True)
    return directory(key, f"{title} {date:%Y/%m/%d}", children)


def thumbnail(room, day, times):
    if room not in LABEL or not TIMES.fullmatch(times):
        raise ValueError
    date_of(day)
    folder = ROOT / day
    path = folder / f"{LABEL[room]}-01-{times}.mp4"
    if folder.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError
    # Read only the opened MP4. Never let a playlist reference another file or URL.
    with path.open("rb") as clip:
        return subprocess.check_output([
            "ffmpeg", "-v", "error", "-threads", "1", "-protocol_whitelist", "pipe",
            "-f", "mov", "-i", "pipe:0", "-frames:v", "1", "-vf", "scale=240:-2",
            "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1",
        ], stdin=clip, timeout=8, stderr=subprocess.DEVNULL)


class ThumbnailView(HomeAssistantView):
    requires_auth = True
    url = "/api/indoor_video/{room}/{day}/{times}"
    name = "api:indoor_video_thumbnail"

    def __init__(self, hass):
        self.hass = hass
        self.limit = asyncio.Semaphore(2)

    async def get(self, request, room, day, times):
        async with self.limit:
            try:
                image = await self.hass.async_add_executor_job(thumbnail, room, day, times)
            except (ValueError, OSError, subprocess.SubprocessError) as err:
                raise web.HTTPNotFound from err
        if not image:
            raise web.HTTPNotFound
        return web.Response(body=image, content_type="image/jpeg", headers={"Cache-Control": "private, max-age=300"})


class IndoorMedia(MediaSource):
    name = ARCHIVE_TITLE

    def __init__(self, hass):
        super().__init__(DOMAIN)
        self.hass = hass

    async def async_browse_media(self, item):
        return await self.hass.async_add_executor_job(browse, item.identifier)


async def async_get_media_source(hass):
    hass.http.register_view(ThumbnailView(hass))
    return IndoorMedia(hass)
