#!/usr/bin/env bash
# Run on MAIN from its local console. A rollback copy is kept in /var/backups.
set -euo pipefail
export PATH=/usr/bin:/usr/sbin
cd -- "$(dirname -- "$(realpath -- "$0")")"
[[ $EUID == 0 && $(hostname) == MAIN ]] || { echo 'Run with sudo on MAIN.'; exit 1; }
umask 077
zones=/etc/firewalld/zones
unit=/etc/systemd/system/main-guard.service
guard=/etc/main-guard.nft
daemon=/etc/docker/daemon.json
backup=/var/backups/main-firewall
rollback() {
  [[ -f "$backup/ready" ]] || return 1
  install -m644 "$backup/public.xml" "$zones/public.xml"
  install -m644 "$backup/daemon.json" "$daemon"
  rm -f "$zones/tailprivate.xml"
  firewall-cmd --reload
  systemctl disable --now main-guard.service 2>/dev/null || true
  nft destroy table inet main_guard
  rm -f "$unit" "$guard"
  systemctl daemon-reload
  mv "$backup" "$backup.restored.$(date +%s)"
}
if [[ ${1:-} == rollback ]]; then rollback; exit; fi
[[ ! -e $backup && ! -e $unit && ! -e $guard && ! -e "$zones/tailprivate.xml" ]] || { echo 'Already installed or backup present. Inspect first.'; exit 1; }
echo "ead89b400030e747248c70d42b11dc554b2cc96a02ff472dc6e705294a528cf4  $zones/public.xml" | sha256sum -c -
if nft list table inet main_guard &>/dev/null; then echo 'Existing main_guard table'; exit 1; fi
firewall-cmd --state
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cp -r /etc/firewalld "$tmp/"
cp public.xml tailprivate.xml "$tmp/firewalld/zones/"
cp main-guard.{service,nft} "$tmp/"
firewall-offline-cmd --system-config="$tmp/firewalld" --check-config
nft -c -f "$tmp/main-guard.nft"
systemd-analyze verify "$tmp/main-guard.service"
jq '.["default-network-opts"].bridge["com.docker.network.bridge.host_binding_ipv4"]="127.0.0.1"' "$daemon" > "$tmp/daemon.json"
dockerd --validate --config-file="$tmp/daemon.json"
install -d -m700 "$backup"
cp "$zones/public.xml" "$daemon" "$backup/"
touch "$backup/ready"
trap 'trap - ERR; echo "Apply failed. Restoring previous configuration."; rollback; exit 1' ERR
install -m644 "$tmp/main-guard.nft" "$guard"
install -m644 "$tmp/main-guard.service" "$unit"
systemctl daemon-reload
systemctl enable --now main-guard.service
install -m644 "$tmp/firewalld/zones/public.xml" "$zones/public.xml"
install -m644 "$tmp/firewalld/zones/tailprivate.xml" "$zones/tailprivate.xml"
install -m644 "$tmp/daemon.json" "$daemon"
firewall-cmd --reload
firewall-cmd --zone=tailprivate --query-interface=tailscale0
firewall-cmd --zone=tailprivate --query-service=ssh
test -z "$(firewall-cmd --zone=public --list-ports)"
if firewall-cmd --zone=public --query-service=ssh; then false; fi
nft list table inet main_guard >/dev/null
echo 'MAIN firewall active. Docker defaults take effect on next daemon start.'
