# Set up the external drive mirror

The weekly job copies Main onto Backup with `rsync --delete`. A file removed from Main will also be removed from Backup. Identify both drives before enabling the timer on a new host.

1. Connect the drives. From the repo root, run `bash config/host/find-drive-uuids.sh`. Match each physical drive by its label, size and UUID.
2. Set the source and destination UUIDs, mount points and local owner in [sync-drives.sh](sync-drives.sh).
3. Run `./host-install` from the repo root. It installs and enables the tracked system timer. To change the schedule, edit [drive-sync.timer](systemd/system/drive-sync.timer) and rerun the installer.

Inspect the next run and the service's most recent output with:

```sh
systemctl list-timers --all drive-sync.timer
journalctl -u drive-sync.service -n 50
```
