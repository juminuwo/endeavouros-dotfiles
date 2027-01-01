"""Run once inside the HA container with the recorder module path."""
import sys
sys.path.insert(0, sys.argv[1])
from recorder import ROOT, ROOMS, NAME, finish

for _, room in ROOMS.values():
    folder = ROOT / room
    if folder.is_symlink() or not folder.is_dir():
        continue
    for clip in sorted(folder.iterdir()):
        if NAME.fullmatch(clip.name):
            print(finish(clip, clip))
    if not any(folder.iterdir()):
        folder.rmdir()
