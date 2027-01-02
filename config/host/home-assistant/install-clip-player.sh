#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
file="$tmp/hls.js-1.7.5.tgz"
npm pack --pack-destination "$tmp" --ignore-scripts --silent hls.js@1.7.5
test "$(openssl dgst -sha512 -binary "$file" | openssl base64 -A)" = "QeE7+eC4fQ5LoeUbfg86tf6M5Nr9LMPMtRCRN42SsKM7AAKGjNULFFlWfKlNZDtBbFBmwQ8VM/pKIcx7TvNE5g=="
tar -xOf "$file" package/dist/hls.light.min.mjs > "$tmp/hls-1.7.5.js"
tar -xOf "$file" package/LICENSE > "$tmp/hls-1.7.5.LICENSE.txt"
node render-site.cjs
for asset in "$tmp"/hls-1.7.5.* "$HOME/services/home-assistant/rendered/"{security-clip,camera-index,home-overview}.js; do
  docker compose cp "$asset" "home-assistant:/config/www/${asset##*/}"
done
