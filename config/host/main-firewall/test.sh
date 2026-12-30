#!/usr/bin/env bash
# Run unprivileged. No changes to the host network or system configuration.
set -euo pipefail
cd -- "$(dirname -- "$(realpath -- "$0")")"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cp -r /etc/firewalld "$tmp/"
cp ./*.xml "$tmp/firewalld/zones/"
unshare -Urn firewall-offline-cmd --system-config="$tmp/firewalld" --check-config
systemd-analyze verify ./main-guard.service
unshare -Urn bash -e <<'TEST'
nft -f main-guard.nft
nft -f main-guard.nft
unshare -n sleep 30 & p=$!
unshare -n sleep 30 & d=$!
trap 'kill "$p" "$d" 2>/dev/null || :' EXIT
sleep .2
for def in eno1:192.168.50 wlan0:192.0.2 tailscale0:100.68.1 br-test:172.18.0; do
  iface=${def%:*}
  net=${def#*:}
  dest=$p
  if [[ $iface == br-test ]]; then dest=$d; fi
  ip link add "$iface" type veth peer name "p$iface"
  ip link set "p$iface" netns "$dest"
  ip addr add "$net.1/24" dev "$iface"
  ip link set "$iface" up
  nsenter -t "$dest" -n ip addr add "$net.2/24" dev "p$iface"
  nsenter -t "$dest" -n ip link set "p$iface" up
done
nsenter -t "$d" -n ip route add default via 172.18.0.1
sysctl -qw net.ipv4.ip_forward=1
iptables -t nat -A PREROUTING -p tcp --dport 8096 -j DNAT --to-destination 172.18.0.2:8096
iptables -t nat -A PREROUTING -p tcp --dport 54322 -j DNAT --to-destination 172.18.0.2:5432
server='import socket,sys,time
socks=[]
for port in map(int,sys.argv[1:]):
 s=socket.socket();s.bind(("",port));s.listen();socks.append(s)
time.sleep(10)'
nsenter -t "$d" -n python3 -c "$server" 8096 5432 &
python3 -c "$server" 22 8123 8443 53317 54321 &
listener=$!
trap 'kill "$p" "$d" "$listener" 2>/dev/null || :' EXIT
sleep .3
nsenter -t "$p" -n python3 - <<'PY'
import socket
for addr, allowed in [("192.168.50.1",{8096,8123,53317}),("192.0.2.1",set()),("100.68.1.1",{22,8096,8443})]:
 for port in [22,8096,8123,8443,53317,54321,54322]:
  # Public 8443 is filtered by firewalld, outside this nftables-only test.
  if port==8443 and addr!="100.68.1.1": continue
  with socket.socket() as s:
   s.settimeout(.25)
   actual=s.connect_ex((addr,port))==0
   assert actual==(port in allowed),(addr,port,actual)
 print(addr,"host and forwarded port checks passed")
PY
TEST
