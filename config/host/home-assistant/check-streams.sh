#!/bin/bash
# Probe both streams every five minutes for one day. Never save footage.
set -u
end=$((SECONDS + 86400))
while ((SECONDS < end)); do
    for camera in kitchen living; do
        if timeout 15 ffmpeg -nostdin -loglevel error -rtsp_transport tcp -i "rtsp://127.0.0.1:8561/$camera" -map 0:v:0 -frames:v 15 -f null -; then
            echo "$camera OK"
        else
            echo "$camera FAILED"
        fi
    done
    sleep 300
done
