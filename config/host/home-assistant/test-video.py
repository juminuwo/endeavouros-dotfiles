"""Run in the HA container with python -B, passing the recorder folder."""
import asyncio
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
import recorder

async def test():
    real = asyncio.create_subprocess_exec
    async def synthetic(*args):
        return await real("ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                          "testsrc2=size=320x240:rate=15", "-c:v", "libx264",
                          *args[args.index("-t"):])
    for _, directory in recorder.ROOMS.values():
        with tempfile.TemporaryDirectory(dir=recorder.ROOT, prefix=".video-test-") as tmp:
            root = Path(tmp)
            label=recorder.LABEL[directory]
            other=next(x for x in recorder.LABEL.values() if x!=label)
            c=root/directory/"event-20270601-235959-000000.mp4"
            assert recorder.day_folder(c).name=="06022027"
            a=root/"12312026"
            b=root/"01012027"
            a.mkdir()
            b.mkdir()
            name=label+"-01-120000-120100.mp4"
            (a/name).write_bytes(bytes(50))
            (b/name).write_bytes(bytes(50))
            keep=a/(other+"-01-120000-120100.mp4")
            keep.write_bytes(bytes(500))
            recorder.prepare(c,100,40)
            assert not (a/name).exists() and (b/name).exists() and keep.exists()
            with patch.object(asyncio, "create_subprocess_exec", synthetic):
                await recorder.capture("dummy", c, lambda: False, 2)
                assert not list(recorder.day_folder(c).iterdir())
                await recorder.capture("dummy", c, lambda: True, 2)
            final=root/"06022027"/(label+"-01-005959-010001.mp4")
            subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(final),"-f","null","-"],check=True)
            print(directory, "cross-year quota, BST, presence and playback OK")
asyncio.run(test())
