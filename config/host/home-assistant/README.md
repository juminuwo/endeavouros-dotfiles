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

## Home overview

The `/overview` panel uses the same rendered asset installer and integration as the Camera panel. Set the account’s default dashboard to Overview and keep the built-in Home panel at `/home` as a fallback. The light switches issue explicit on or off commands. Tap the rest of each tile for Home Assistant controls. The weather header uses household Wi-Fi presence, and the Cameras button opens `/camera`. The Home Assistant dark colour scheme applies only to this panel.

## Camera profile

Overview shows the selected camera profile and its effective armed state. Auto follows the household Wi-Fi sensor. Home disarms Home Assistant camera recordings and alerts, including the Garage monitor and pending notifications. Away arms them regardless of phone presence. The selection survives restarts until changed. This setting leaves manual live viewing, camera SD cards, household presence and garden lighting alone.

Merge the rendered `camera-profile.yaml` entries into the existing input_select and template sections, keeping the household sensor. Both the recorder and automation use `sensor.camera_profile_state`. Only an explicit not_home value arms them. Kitchen uses onboard motion and person detection. Living Room combines its onboard person signal with local motion detection outside the crate. The combined signal stays on while either is active, with a two-second gap before clearing to avoid double triggers. The notification prefers Person if detected within the 90-second delay. A motion-only clip carries a user.ha_detection file attribute. Preserve extended attributes when moving recordings. Older untagged clips retain the Person label.

## Living Room crate and day/night changes

Merge the binary_sensor platform in video-config.yaml alongside the existing garden platform. While armed, MAIN samples the Living Room feed at up to four frames per second using Reostream. The CRATE polygon in custom_components/indoor_video/binary_sensor.py is in full-frame percentages. It excludes the crate and its open door from motion analysis only. Recheck the polygon if the camera pans or the crate moves. All person events sent by the camera remain eligible. An exclusion configured on the camera itself may stop it sending some person events. When disarmed, the local detector stops and discards its samples. If the stream is unavailable the monitor retries after ten seconds and the person trigger remains enabled.

For Kitchen and Living Room, the notification check runs after the 90-second wait. It suppresses brief motion-only episodes starting within ten seconds either side of a reported day/night switch. Motion continuing beyond the window is eligible, and later episodes are checked independently. This does not delete or delay clips. Run test-zones.py in the HA container with the rendered video-automation.yaml in the working directory to test synthetic movements, presence and transition handling.

## Away rules and Garage

While armed, the Garage worker samples colour from the same decoded frames. At the 90-second check, Home Assistant suppresses a Garage push only for a completed clip with a clear monochrome-to-colour or reverse change and no motion outside 1.5 seconds either side of detection. A missing baseline, a sample gap over one second or uncertain colour keeps the alert eligible. Recordings remain available. Brief movement entirely within the switch can be indistinguishable from the switch itself.

In Auto mode, an armed detection starts one shared five-second ASUSWRT client refresh loop. Each later detection extends the window to 90 seconds after that detection. Each alert keeps its own deadline and checks for a recent router update before sending. Disarming cancels pending alerts and extra polling. Manual Away retains the same delay and ignores phone presence. The normal 30-second router timer remains in place. The custom integration uses the installed ASUSWRT runtime update_devices method. A failed extra refresh leaves the normal polling and notification checks in place. Run test-arrival.py inside the HA container with the rendered video-automation.yaml in the working directory.

Merge the sensor in `wifi-presence.yaml` under the template sensor list. ASUSWRT tracks devices by network address. The Pixel 7 has two confirmed identities (main Wi-Fi and the garage extender). The Pixel 9 uses only its original identity. Enable the listed router trackers in HA and verify their actual entity IDs for each installation. In Auto, any home state disarms the cameras. Unknown or unavailable trackers prevent arming unless another tracker already establishes that someone is home. If Android changes its network address, recheck the mapping.

The Garage ONVIF motion region reported on continuously. Its registry entry identifies the camera device even when its video profile changes. While armed, MAIN reads one H.264 stream, samples 160×90 greyscale images at up to four per second and checks for changes in two consecutive samples after compensating for brightness shifts. The same worker buffers five seconds of compressed video in memory, starting at a decodable keyframe. Keyframe spacing can extend the lead-in slightly. A cold start or the 4 MB packet limit can shorten it. The buffer exists only while armed and is discarded on disarm or disconnect. Motion writes the buffered packets followed by up to 60 seconds of video without audio. Links and filenames use the first frame’s time, while the notification delay begins at detection. Sustained movement continues into the next segment. The existing recorder handles storage, retention and naming. Garage clips use the Motion label and have their own 2 GB allowance.

The reserved Garden/GarageInside link carries a UTC timestamp through the installed Tasker v4 validation. The clip panel decodes it locally, without a Reolink lookup. No phone reimport is needed. Run `docker compose exec -T -w /config home-assistant python -B - <test-garage.py` for isolated synthetic tests.

## Camera sidebar

The indoor_video integration registers `/camera` for signed-in users. Run `bash install-clip-player.sh` to install the rendered Camera and clip panels, and restart Home Assistant after updating the integration. The Camera page loads Reolink snapshots on entry. The Garage row has View live and Recordings. Loading the panel does not request a Garage preview. View live opens the camera dialog. Recordings opens the Reolink resolution picker for Garden and Doorbell. For Kitchen, Living Room and Garage it opens Media → Home Assistant recordings (no SD card) filtered by room. This displays YYYY/MM/DD folders and authenticated thumbnails with start time, duration and the Person or Motion trigger. The raw Local media directory retains the Reolink desktop export names. Browse recordings in the clip player opens the corresponding camera archive. Today’s recordings skips to the current date (low resolution for Garden).

Sidebar visibility is per account. Edit the sidebar to hide Map, Energy and History without disabling their integrations.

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
2. Merge the helpers in `camera-profile.yaml`. Merge the single automation in `video-automation.yaml` by ID into `/config/automations.yaml`. Preserve other automations. Verify the Reolink entities, household Wi-Fi presence sensor and mobile app target exist.
3. From the repository directory run `bash install-clip-player.sh` to rebuild the private files and install the viewer and HLS library. Check the configuration before restarting HA.
4. Use the [Tasker import instructions](tasker/README.md) with the rendered XML files. The phone needs its own authorised Tailscale and HA sessions.

For first-time setup, provision the two Reolink integrations before generating Reostream settings, then start the bridge with `docker compose up -d reostream`.

Reostream publishes RTSP on loopback port 8561. Its control and HTTP endpoints stay inside the container. Run `bash reostream-init.sh` only for initial provisioning or after a camera credential/address change. It regenerates the private TOML from the two HA Reolink entries and rotates the control password. Restart Reostream after regeneration. Keep the TOML outside Git.

The HA container mounts only /mnt/Main/Videos/Security at /media/Security. The recorder creates shared MMDDYYYY subdirectories in Europe/London time. Files follow the Reolink pattern CAMERA-01-HHMMSS-HHMMSS.mp4. Quotas span dates per camera. To migrate old event files when no recording is active, run `docker compose exec -T home-assistant python -B - /config/custom_components/indoor_video <migrate-clips.py`. MAIN's shared filesystem allows other local users to read and modify files. Jellyfin does not mount this folder. HA accounts with media access can view clips. Remote playback requires connectivity to HA.

The pre-install YAML copies have the .before-video suffix.

Kitchen and Living Room write H.264 video only in up to 60-second MP4s while the camera profile is armed. Ongoing detection starts another segment. Disarming stops capture and retains already captured footage. Each writer reserves 96 MB against a 2,000,000,000 byte budget and removes oldest matching completed files before starting. Keep these folders dedicated to this recorder. The notification waits 90 seconds. Opening an unfinished clip polls for completion. Garden links use Home Assistant’s Reolink media browser to find the SD card clip containing the detection time in the camera’s local time zone (Europe/London). The clip player opens the matching camera with View live. Run `bash install-clip-player.sh` to deploy the panel and its local, checksum-pinned HLS player. Today’s recordings opens the current London date in the local Security directory or on the Garden SD card. Run `node test-clip.cjs` to check link handling.

Run checks from this directory.

```sh
docker compose exec -T home-assistant python -B - /config/custom_components/indoor_video <test-video.py
docker compose exec -T -w /config home-assistant python -B - <test-events.py
journalctl --user -u indoor-video-check
```

To revert this installation, first compare both live YAML files with their .before-video copies and preserve any subsequent edits. Restore the prior automation and remove the indoor_video configuration and camera platform. Restart HA before stopping Reostream. Saved clips remain on disk.
