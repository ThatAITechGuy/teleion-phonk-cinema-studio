#!/bin/sh
set -eu
cd "$(dirname "$0")"
# The reference is a still sleeve. Keep original framing and the flash photo grain.
ffmpeg -nostdin -v error -y -loop 1 -framerate 24 -i assets/contact.png -i audio/.state/contact.wav -t 101.5 \
 -vf "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos:out_color_matrix=bt709,crop=1920:1080,setsar=1,format=yuv420p,fade=t=out:st=100:d=1.45" \
 -c:v libx264 -threads 4 -preset veryfast -crf 13 -tune stillimage -g 240 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 256k -af "volume=-1dB,afade=t=out:st=100.5:d=1" -movflags +faststart -metadata title='Contact' -metadata artist='Night Relay' releases/contact.mp4
