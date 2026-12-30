# Home Assistant on MAIN

Docker Compose runs Home Assistant Container with host networking for LAN discovery. The image version and digest live in Git. Accounts, credentials, automations and the database live under `~/services/home-assistant/config`. The service has no privileged mode, USB mappings or D-Bus mount. Local radios require integration-specific access. Home Assistant OS apps require separate services with the Container install. [Home Assistant on Linux](https://www.home-assistant.io/installation/linux/) · [Container and OS comparison](https://www.home-assistant.io/faq/ha-vs-hassio/)

## First start

```sh
mkdir -p -m 700 "$HOME/services/home-assistant/config"
cd ~/git/endeavouros-dotfiles/config/host/home-assistant
docker compose up -d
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
