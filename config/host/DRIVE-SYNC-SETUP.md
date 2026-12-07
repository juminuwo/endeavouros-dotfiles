# Set up the external drive mirror

MAIN runs the weekly mirror from the volume named Main to the volume named Backup. The job uses `rsync --delete`, so a file removed from Main will also be removed from Backup. Follow these steps when setting up MAIN or moving the mirror to its replacement. [Machine installation guide](../../README.md#installation-by-machine)

1. Connect the drives. From the repo root, run `bash config/host/find-drive-uuids.sh`. Match each physical drive by its label, size and UUID.
2. Set the source and destination UUIDs, mount points and local owner in [sync-drives.sh](sync-drives.sh).
3. Check that the service's `ExecStart` path points to the checkout on the mirror host. [Drive sync service](systemd/system/drive-sync.service)
4. Run `./host-install` from the repo root as part of MAIN setup. It installs and enables the system timer. To change the schedule, edit the timer and rerun the installer. [Drive sync timer](systemd/system/drive-sync.timer)

Inspect the next run and the service's most recent output with:

```sh
systemctl list-timers --all drive-sync.timer
journalctl -u drive-sync.service -n 50
```
