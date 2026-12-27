#!/bin/zsh
set -eu
cd "${0:A:h}"
../.venv/bin/python render.py lowbeam 600 --rate 6.8 --gop 2 --opts '{"mode":"film","w":1920,"h":816,"fps":24,"samples":10,"key":0.59,"ambient":0.155,"reflect":0.56,"ev":1.22,"cube":256,"mirror":0.72,"shutter":0.51,"grain":0.55,"wb":[0.967,1.007,1.064]}'
