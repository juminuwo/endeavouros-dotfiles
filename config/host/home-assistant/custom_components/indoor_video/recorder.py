"""Record into a shared Reolink-style date tree, budgeting each camera separately."""
import asyncio
from datetime import datetime, timedelta, UTC
from pathlib import Path
import os
import re
import subprocess
from zoneinfo import ZoneInfo

ROOT = Path("/media/Security")
ROOMS = {"Kitchen": ("kitchen", "Kitchen"), "Living room": ("living", "Living-Room")}
LABEL = {"Kitchen": "Example House Kitchen", "Living-Room": "Example House Living Room", "Garage": "Example House Garage Inside"}
ZONE = ZoneInfo("Europe/London")
LIMIT = 2_000_000_000
RESERVE = 96_000_000
NAME = re.compile(r"event-\d{8}-\d{6}-\d{6}\.mp4")

def source(room):
    return "rtsp://127.0.0.1:8561/" + ROOMS[room][0]

def start(dest):
    return datetime.strptime(dest.name, "event-%Y%m%d-%H%M%S-%f.mp4").replace(tzinfo=UTC)

def day_folder(dest):
    return dest.parent.parent / start(dest).astimezone(ZONE).strftime("%m%d%Y")

def ensure_day(folder):
    folder.mkdir(exist_ok=True)
    if folder.is_symlink() or not folder.is_dir():
        raise OSError("Invalid recording directory")

def prepare(dest, limit=LIMIT, reserve=RESERVE):
    root = dest.parent.parent
    prefix = LABEL[dest.parent.name] + "-01-"
    ensure_day(day_folder(dest))
    old = []
    used = 0
    for day in root.iterdir():
        if day.is_symlink() or not day.is_dir() or not re.fullmatch(r"\d{8}", day.name):
            continue
        for path in day.glob(prefix + "*"):
            if path.is_symlink() or not path.is_file():
                continue
            if path.suffix == ".part" and NAME.fullmatch(path.name[len(prefix):-5]):
                path.unlink()
                continue
            if re.fullmatch(r"\d{6}-\d{6}\.mp4", path.name[len(prefix):]):
                used += path.stat().st_size
                old.append((day.name[4:] + day.name[:4], path))
    for _, path in sorted(old):
        if used + reserve <= limit:
            break
        size = path.stat().st_size
        path.unlink()
        used -= size
    if used + reserve > limit:
        raise OSError("Cannot reserve space for recording")

async def capture(url, dest, allowed, seconds=60):
    for attempt in range(4):
        if not allowed():
            return
        try:
            return await attempt_capture(url, dest, allowed, seconds)
        except ConnectionError:
            if attempt == 3:
                raise
            await asyncio.sleep(2 ** (attempt + 1))

async def attempt_capture(url, dest, allowed, seconds):
    await asyncio.to_thread(prepare, dest)
    if not allowed():
        return
    tmp = day_folder(dest) / (LABEL[dest.parent.name] + "-01-" + dest.name + ".part")
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg", "-nostdin", "-v", "error", "-n", "-rtsp_transport", "tcp",
        "-timeout", "8000000", "-i", url, "-map", "0:v:0", "-c:v", "copy",
        "-t", str(seconds), "-fs", str(RESERVE-4_000_000),
        "-movflags", "+faststart", "-f", "mp4", str(tmp))
    waiter = asyncio.create_task(proc.wait())
    try:
        async with asyncio.timeout(seconds + 18):
            while proc.returncode is None:
                if not allowed():
                    proc.terminate()
                    await proc.wait()
                    break
                await asyncio.wait([waiter], timeout=1)
        if proc.returncode and allowed():
            raise ConnectionError(f"FFmpeg exited {proc.returncode}")
        return await asyncio.to_thread(finish, tmp, dest)
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
        await asyncio.to_thread(tmp.unlink, missing_ok=True)

def finish(tmp, dest):
    if not tmp.is_file() or tmp.is_symlink() or not 1024 < tmp.stat().st_size <= RESERVE:
        raise OSError("No usable recording")
    duration = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", str(tmp)], timeout=10))
    begin = start(dest)
    end = (begin + timedelta(seconds=duration)).astimezone(ZONE)
    name = f"{LABEL[dest.parent.name]}-01-{begin.astimezone(ZONE):%H%M%S}-{end:%H%M%S}.mp4"
    folder = day_folder(dest)
    ensure_day(folder)
    final = folder / name
    # Publish atomically and never overwrite an existing recording.
    final.hardlink_to(tmp)
    tmp.unlink()
    return final


def mark_motion(path):
    # Keep the Reolink filename and avoid orphaned metadata files on rotation.
    os.setxattr(path, "user.ha_detection", b"Motion", follow_symlinks=False)


def detection_label(room, path):
    if room == "Garage":
        return "Motion"
    try:
        if os.getxattr(path, "user.ha_detection", follow_symlinks=False) == b"Motion":
            return "Motion"
    except OSError:
        pass
    # Existing indoor clips predate motion recording.
    return "Person"
