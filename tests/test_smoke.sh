#!/bin/bash
set -e
cd "$(dirname "$0")/.."
python3 make_video.py --input examples/product.json --output output/demo.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 output/demo.mp4
test -f output/demo.srt && echo "srt ok"
echo "smoke ok"







