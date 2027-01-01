#!/bin/bash
set -euo pipefail
umask 077
dir="$HOME/services/reostream"
mkdir -p "$dir"
tmp=$(mktemp "$dir/.new.XXXXXX")
trap 'rm -f "$tmp"' EXIT
cat > "$tmp" <<CONFIG
listen = "127.0.0.1:8560"
[rtsp]
listen = "0.0.0.0:8561"
[control]
listen = "127.0.0.1:8562"
password = "$(openssl rand -hex 32)"
CONFIG
jq -er --arg mode "${1:-both}" '
[.data.entries[] | select(.domain=="reolink") |
(if (.title|endswith("Kitchen")) then "kitchen" elif (.title|endswith("Living Room")) and $mode=="both" then "living" else empty end) as $name |
.data | "[[camera]]\nname = \($name|@json)\naddress = \(.host|@json)\nusername = \(.username|@json)\npassword = \(.password|@json)\nstreams = [\"main\"]\nrtsp = [\"main\"]"] |
if length==(if $mode=="both" then 2 else 1 end) then .[] else error("Unexpected camera count") end' "$HOME/services/home-assistant/config/.storage/core.config_entries" >> "$tmp"
mv "$tmp" "$dir/config.toml"
