#!/bin/bash
# ai-video-auto 一键启动 (Linux / Mac): 双击或 ./start.sh
# 检查 ffmpeg -> 装可选依赖(失败也不阻塞) -> 启动网页界面并打开浏览器
set -e
cd "$(dirname "$0")"

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "未找到 ffmpeg, 请先安装:"
  echo "  Mac:     brew install ffmpeg"
  echo "  Ubuntu:  sudo apt install ffmpeg"
  echo "  详见 docs/TUTORIAL.md 第 0 步"
  exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "未找到 python3, 请先安装 Python 3.10+"
  exit 1
fi

# 可选依赖: edge-tts(配音)、pyJianYingDraft(剪映草稿); 装不上也不阻塞, 会自动降级
python3 -c "import edge_tts" 2>/dev/null || python3 -m pip install -q -r requirements.txt 2>/dev/null || echo "可选依赖安装失败, 将以无声+字幕模式运行 (不影响出片)"
python3 -c "import pyJianYingDraft" 2>/dev/null || echo "提示: 未装 pyJianYingDraft, 剪映导出只出 timeline.json"

PORT="${PORT:-8000}"
if [ -z "$NO_BROWSER" ]; then
  (sleep 1; xdg-open "http://127.0.0.1:$PORT/" 2>/dev/null || open "http://127.0.0.1:$PORT/" 2>/dev/null || true) &
fi
echo "正在启动网页界面..."
exec python3 web_ui.py --port "$PORT"
