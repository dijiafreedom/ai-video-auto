@echo off
REM ai-video-auto 一键启动 (Windows): 双击 start.bat
REM 检查 ffmpeg -> 装可选依赖(失败也不阻塞) -> 启动网页界面并打开浏览器
cd /d %~dp0

where ffmpeg >nul 2>nul || (
  echo 未找到 ffmpeg，请先安装：到 https://ffmpeg.org/download.html 下载，
  echo 解压后把 bin 目录加到 PATH，详见 docs\TUTORIAL.md 第 0 步
  pause
  exit /b 1
)
where python >nul 2>nul || (
  echo 未找到 python，请先安装 Python 3.10+（安装时勾选 Add to PATH）
  pause
  exit /b 1
)

REM 可选依赖：edge-tts（配音）、pyJianYingDraft（剪映草稿）；装不上也不阻塞，会自动降级
python -c "import edge_tts" 2>nul || pip install -q -r requirements.txt 2>nul || echo 可选依赖安装失败，将以无声+字幕模式运行（不影响出片）
python -c "import pyJianYingDraft" 2>nul || echo 提示：未装 pyJianYingDraft，剪映导出只出 timeline.json

start http://127.0.0.1:8000/
echo 正在启动网页界面...
python web_ui.py --port 8000
