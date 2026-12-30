# MAIN inbound access

Run from MAIN’s local console. SSH over the regular LAN will stop accepting new connections. Keep Tailscale running for SSH. Verify the target host, interfaces and home IPv4 subnet before applying to a changed network.

```sh
cd ~/git/endeavouros-dotfiles/config/host/main-firewall
./test.sh
sudo ./apply.sh
```

The installer checks the previous public zone, validates the configuration, backs up the original files in /var/backups/main-firewall and reloads firewalld. It installs a separate nftables table because Docker can forward published ports independently of host input rules. It leaves Docker running. New Docker bridge networks default to localhost publishing after the next daemon start. Existing networks keep their options. Jellyfin’s compose file requests an explicit IPv4 publication. The nftables guard limits access to the home subnet and Tailscale.

| Source | Access |
|---|---|
| Home IPv4 LAN on Ethernet and Wi-Fi | Jellyfin, Home Assistant, LocalSend TCP and SoundWire UDP |
| Tailscale | SSH, Serve on 443 and Home Assistant HTTPS on 8443, Jellyfin and camera streaming on 18555 |
| Public zone discovery and addressing | mDNS and DHCPv6 client |
| Localhost | Development servers and tunnel backends |

Tailscale access policies still apply. The guard limits inbound Tailscale TCP and UDP, including dynamic peer API ports. Revisit those restrictions if using Taildrop. Outbound Cloudflare Tunnel routes remain separate from inbound firewall rules. The tests use isolated Linux network namespaces and check host and forwarded traffic. They validate firewalld XML separately.

## Verify

```sh
firewall-cmd --zone=public --list-all
firewall-cmd --zone=tailprivate --list-all
sudo nft list table inet main_guard
docker ps --format '{{.Names}} {{.Ports}}'
```

Test remote access from a phone on mobile data with Tailscale connected. Use the Tailscale HTTPS name on port 8443 for Home Assistant. Port 8123 remains available to the home LAN. Serve proxies through 127.0.0.1, the only trusted HTTP proxy.

## Restore the previous firewall and Docker defaults

```sh
sudo ~/git/endeavouros-dotfiles/config/host/main-firewall/apply.sh rollback
```

Rollback restores the saved public zone and Docker daemon configuration. If the daemon has already restarted, its restored defaults apply at its next startup. Rollback leaves application-specific changes in place.
