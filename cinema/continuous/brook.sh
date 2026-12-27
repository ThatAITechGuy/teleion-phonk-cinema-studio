#!/bin/zsh
set -eu
cd "${0:A:h}"
py=../.venv/bin/python
$py long_audio.py brook &
aud=$!
$py render.py brook 144 --opts '{"mode":"brook","bank":true,"w":1920,"h":1080,"ev":1.08,"wave":0.78,"clarity":0.82,"foam":0.38,"glisten":0.95,"reflection":0.74,"wb":[1.06,1.06,1],"samples":2}' --rate 7 --gop 2
wait $aud
$py finish.py brook
