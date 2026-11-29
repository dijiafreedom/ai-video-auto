#!/bin/bash
# 冒烟测试 v2: 无声版单条 + 批量 + 剪映导出, 校验时长/分辨率/字幕
set -e
cd "$(dirname "$0")/.."
rm -rf output
python3 make_video.py --project projects/demo-shuibei.json --output output/demo.mp4 --no-voice
ffprobe -v error -show_entries format=duration -of csv=p=0 output/demo.mp4
ffprobe -v error -show_entries stream=width,height,codec_name -of default=nw=1 output/demo.mp4
test -f output/demo.srt && echo "srt ok"
python3 batch.py --no-voice --output-dir output/batch
test -f output/batch/summary.json && echo "batch summary ok"
python3 export_jianying.py --project projects/demo-shuibei.json --output-dir output/jianying --no-voice
test -f output/jianying/timeline.json && echo "timeline ok"
echo "smoke ok"
