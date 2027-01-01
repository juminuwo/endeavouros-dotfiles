# Home Assistant on MAIN

Docker Compose runs Home Assistant Container with host networking for LAN discovery. The image version and digest live in Git. Accounts, credentials, automations and the database live under `~/services/home-assistant/config`. The service has no privileged mode, USB mappings or D-Bus mount. Local radios require integration-specific access. Home Assistant OS apps require separate services with the Container install. [Home Assistant on Linux](https://www.home-assistant.io/installation/linux/) · [Container and OS comparison](https://www.home-assistant.io/faq/ha-vs-hassio/)

## First start

```sh
mountpoint -q /mnt/Main && mkdir -p /mnt/Main/Videos/Security
mkdir -p -m 700 "$HOME/services/home-assistant/config"
cd ~/git/endeavouros-dotfiles/config/host/home-assistant
docker compose up -d home-assistant
```

Open [Home Assistant on MAIN](http://localhost:8123) and create the owner account. From another LAN device, use MAIN's LAN address on port 8123. Keep that port off your router's port-forwarding list. MAIN must stay awake for automations to run.

## Daily use

Run these from the Compose directory as needed.

| Action | Command |
| --- | --- |
| Start or apply Compose changes | `docker compose up -d` |
| Stop | `docker compose stop` |
| Check status | `docker compose ps -a` |
| Follow logs | `docker compose logs -f --tail=100` |

Docker restarts the service after a crash or reboot. An explicit stop keeps it stopped until you start it again.

## Shared CLI access on MAIN

The dotfiles install `home-assistant` into `~/.local/bin` and publish its skill through the shared agent skill directory. Codex and the local Hermes gateway use the same Unix account and enrollment. Node and `systemd-creds` provide the runtime.

```sh
home-assistant enroll
home-assistant status
home-assistant state switch.garden_light
```

Open the enrollment URL in a browser on MAIN and sign in to Home Assistant once. The CLI stores one OAuth refresh credential encrypted for this Unix user and machine at `~/.config/home-assistant/cli.cred`. It exchanges it for a short-lived API token over loopback when needed. The source tree, chat and Hermes environment carry no token. The enrollment inherits the Home Assistant account's permissions. The CLI exposes state reads and on/off commands for lights and switches.

Run `home-assistant revoke` to revoke the shared session and remove the local credential. You can also revoke the session from your Home Assistant profile. Enroll again after revocation, expiry from inactivity, or migration to another machine. [Home Assistant authentication API](https://developers.home-assistant.io/docs/auth_api/)

## Private remote access on MAIN

Use Tailscale Serve on HTTPS port 8443. Port 443 belongs to another application. Leave Funnel disabled. Recreate only the Home Assistant route if needed:

```sh
tailscale serve --bg --https=8443 http://127.0.0.1:8123
tailscale serve status
```

The HTTP settings on this installation are managed by Home Assistant after its YAML migration. Enable forwarded IP handling and trust only 127.0.0.1 as the proxy. Confirm the pending settings after testing HTTPS and the local connection. Keep normal Home Assistant sign-in enabled.

For Android, use the HTTPS URL from Serve as the external address and the LAN HTTP address on port 8123 as the internal address. Select the actual home Wi-Fi network and enable Tailscale DNS on the phone. Leave VPN detection out of the home network list so a remote VPN connection selects the external address. Test on mobile data before travel.

## Garden wall lantern

Copy `custom_components/garden_lantern` into `/config/custom_components/`.
Add this entry to the live configuration, substituting the garden camera entity.

```yaml
binary_sensor:
  - platform: garden_lantern
    camera: camera.your_garden_fluent
    scan_interval: 2
```

The sensor checks two consecutive frames while the sun is below the horizon
and `sensor.household_wifi_presence` is home. It compares the lantern with a
nearby reference area in memory. Recalibrate the rectangles in `binary_sensor.py`
if the camera moves. The expected Fluent image is 1536 × 576. With the garden
lights off and on respectively, the unlit lantern measured 16% and 30% brightness.
The lit lantern measured 99% and 92%. Test all four combinations after adjustment.

The live garden automation uses `binary_sensor.garden_wall_lantern` and a
`lantern` option on `input_select.garden_light_session`. It leaves manually
enabled lights alone. When the lantern goes dark, an active person or pet
detection takes over the lighting session. Otherwise a lantern-owned session
ends. These automation edits live in Home Assistant. The pre-install copies
are `/config/configuration.yaml.before-lantern` and `/config/automations.yaml.before-lantern`.

## Update and roll back

Before updating, create a backup in **Settings > System > Backups**. Download it and keep it and its emergency kit somewhere outside MAIN. Review the release notes, then update the tag and matching GHCR digest on the `image:` line in `compose.yaml` and record the change in Git. [Home Assistant releases](https://github.com/home-assistant/core/releases) · [Container backup and update guide](https://www.home-assistant.io/common-tasks/container/)

```sh
docker compose pull
docker compose up -d
docker compose logs --tail=100
```

To roll back, restore the earlier image reference from Git and recover the matching pre-update backup. If the new release migrated data, reverting the image alone can leave it incompatible with the older version.

## Indoor video on MAIN

The repository has **example** addresses, camera names, notification targets and Tasker imports. MAIN uses private values in `~/services/home-assistant/site.json`. Keep that file backed up separately. It contains no passwords. To set up another host, copy `site.example.json` there as `site.json` and edit its values. The SSID field accepts letters, numbers, underscores, spaces and hyphens. Use the same home time zone for HA and the cameras.

From this directory run `node render-site.cjs`. This creates `~/services/home-assistant/rendered` without changing the running service. Use the files **from that directory** for the following steps.

1. Install the rendered `custom_components/indoor_video` in `/config/custom_components`. Merge `video-config.yaml` into the existing configuration, combining camera platform lists as needed.
2. Merge the single automation in `video-automation.yaml` by ID into `/config/automations.yaml`. Preserve other automations. Verify the Reolink entities, household Wi-Fi presence sensor and mobile app target exist.
3. From the repository directory run `bash install-clip-player.sh` to rebuild the private files and install the viewer and HLS library. Check the configuration before restarting HA.
4. Use the [Tasker import instructions](tasker/README.md) with the rendered XML files. The phone needs its own authorised Tailscale and HA sessions.

For first-time setup, provision the two Reolink integrations before generating Reostream settings, then start the bridge with `docker compose up -d reostream`.

Reostream publishes RTSP on loopback port 8561. Its control and HTTP endpoints stay inside the container. Run `bash reostream-init.sh` only for initial provisioning or after a camera credential/address change. It regenerates the private TOML from the two HA Reolink entries and rotates the control password. Restart Reostream after regeneration. Keep the TOML outside Git.

The HA container mounts only /mnt/Main/Videos/Security at /media/Security. The recorder creates shared MMDDYYYY subdirectories in Europe/London time. Files follow the Reolink pattern CAMERA-01-HHMMSS-HHMMSS.mp4. Quotas span dates per camera. To migrate old event files when no recording is active, run `docker compose exec -T home-assistant python -B - /config/custom_components/indoor_video <migrate-clips.py`. MAIN's shared filesystem allows other local users to read and modify files. Jellyfin does not mount this folder. HA accounts with media access can view clips. Remote playback requires connectivity to HA.

The pre-install YAML copies have the .before-video suffix.

Each room writes H.264 video only in up to 60-second MP4s while both trackers are away. Ongoing detection starts another segment. Returning home stops capture and retains already captured footage. Each writer reserves 96 MB against a 2,000,000,000 byte budget and removes oldest matching completed files before starting. Keep these folders dedicated to this recorder. The notification waits 45 seconds. Opening an unfinished clip polls for completion. Garden links use Home Assistant’s Reolink media browser to find the SD card clip containing the detection time in the camera’s local time zone (Europe/London). The clip player opens the matching camera with View live. Run `bash install-clip-player.sh` to deploy the panel and its local, checksum-pinned HLS player. Today’s recordings opens the current London date in the local Security directory or on the Garden SD card. Run `node test-clip.cjs` to check link handling.

Run checks from this directory.

```sh
docker compose exec -T home-assistant python -B - /config/custom_components/indoor_video <test-video.py
docker compose exec -T -w /config home-assistant python -B - <test-events.py
journalctl --user -u indoor-video-check
```

To revert this installation, first compare both live YAML files with their .before-video copies and preserve any subsequent edits. Restore the prior automation and remove the indoor_video configuration and camera platform. Restart HA before stopping Reostream. Saved clips remain on disk.
