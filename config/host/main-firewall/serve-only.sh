#!/usr/bin/env bash
# Upgrade MAIN's existing guard after the Home Assistant proxy is verified.
set -euo pipefail
export PATH=/usr/bin:/usr/sbin
cd -- "$(dirname -- "$(realpath -- "$0")")"
[[ $EUID == 0 && $(hostname) == MAIN ]]
guard=/etc/main-guard.nft
zone=/etc/firewalld/zones/tailprivate.xml
systemctl is-active --quiet main-guard.service
cmp <(sed '/iifname "tailscale0" tcp/s/8096, 8123, 8443/8096, 8443/' "$guard") main-guard.nft
cmp <(sed '/port="8123"/d' "$zone") tailprivate.xml
nft -c -f main-guard.nft
backup=$(mktemp -d /var/backups/main-serve.XXXXXX)
cp "$guard" "$zone" "$backup/"
restore() {
  trap - ERR
  install -m644 "$backup/main-guard.nft" "$guard"
  install -m644 "$backup/tailprivate.xml" "$zone"
  systemctl reload main-guard.service
  firewall-cmd --reload
  exit 1
}
trap restore ERR
install -m644 main-guard.nft "$guard"
install -m644 tailprivate.xml "$zone"
systemctl reload main-guard.service
firewall-cmd --reload
firewall-cmd --zone=tailprivate --query-port=8443/tcp
firewall-cmd --zone=tailprivate --query-interface=tailscale0
if firewall-cmd --zone=tailprivate --query-port=8123/tcp; then false; fi
echo "HTTPS-only Home Assistant on Tailscale. Backup: $backup"
